import os
import re
import math
import base64
import logging
from collections import Counter
from groq import Groq, AsyncGroq
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("sarva_ai.groq_service")

# Synchronous client — used by the HTTP POST /chat endpoint (title generation, etc.)
client = Groq(
    api_key=os.getenv("GROQ_API_KEY") or "missing_key"
)

# Async client — used by streaming and async generate functions
async_client = AsyncGroq(
    api_key=os.getenv("GROQ_API_KEY") or "missing_key"
)

DEFAULT_SYSTEM_PROMPT = """You are SARVA AI.
You are an intelligent, helpful, friendly, and professional AI assistant.

You assist with:
- Programming & Coding
- Career Guidance
- Resume Review
- Research & Summary
- Education & DSA
- Productivity & Note-taking
- General Knowledge

Always provide structured, clear, and helpful responses. Use markdown formatting and code block syntax highlighting when appropriate."""

from utils.config import settings

def encode_image_to_base64(file_path: str) -> str:
    """Encode a local image file to base64 string."""
    try:
        with open(file_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        print(f"Error encoding image to base64: {e}")
        return ""

def _retrieve_relevant_chunks(
    text: str,
    query: str,
    top_k: int = 4,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> str:
    """Split extracted document text into overlapping chunks and rank via TF-IDF cosine similarity."""
    if not text or len(text) <= chunk_size * 2:
        return text

    chunks = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        chunks.append(text[start : start + chunk_size])
        start += step

    query_tokens = re.findall(r"\w{3,}", (query or "").lower())
    if not query_tokens:
        return "\n...\n".join(chunks[:top_k])

    chunk_tokens_list = [re.findall(r"\w{3,}", c.lower()) for c in chunks]
    num_docs = len(chunks)
    doc_freq = Counter()
    for tokens in chunk_tokens_list:
        for term in set(tokens):
            doc_freq[term] += 1

    def _tfidf_vec(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = max(1, len(tokens))
        return {
            term: (count / total) * (math.log((num_docs + 1) / (doc_freq.get(term, 0) + 1)) + 1.0)
            for term, count in tf.items()
        }

    q_vec = _tfidf_vec(query_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for idx, tokens in enumerate(chunk_tokens_list):
        c_vec = _tfidf_vec(tokens)
        c_norm = math.sqrt(sum(v * v for v in c_vec.values())) or 1.0
        dot = sum(q_vec[t] * c_vec[t] for t in q_vec if t in c_vec)
        score = dot / (q_norm * c_norm)
        scored.append((score, idx, chunks[idx]))

    scored.sort(key=lambda item: (-item[0], item[1]))
    selected = sorted(scored[:top_k], key=lambda item: item[1])
    return "\n...\n".join(item[2] for item in selected)


def _trim_history(messages_history: list, max_messages: int = 12, max_chars: int = 24000) -> list:
    """Keep the most recent messages within both message count and character budgets."""
    if not messages_history:
        return []
    recent = messages_history[-max_messages:]
    kept = []
    total_chars = 0
    for msg in reversed(recent):
        content = msg.get("content") or msg.get("message") or ""
        msg_len = len(content) if isinstance(content, str) else 500
        if kept and total_chars + msg_len > max_chars:
            break
        kept.append(msg)
        total_chars += msg_len
    kept.reverse()
    return kept


def _classify_groq_error(err: Exception) -> str:
    """Return a clear, user-facing error message based on the Groq exception type."""
    msg = str(err).lower()
    if "429" in msg or "rate_limit" in msg or "rate limit" in msg or "too many requests" in msg:
        return "Rate limit reached on the AI provider. Please wait a few seconds and try again."
    if "401" in msg or "invalid_api_key" in msg or "authentication" in msg or "api key" in msg:
        return "AI service authentication failed. Please check the GROQ_API_KEY configuration."
    if "timeout" in msg or "timed out" in msg:
        return "The AI provider timed out. Please try again."
    if "context_length" in msg or "too large" in msg or "max_tokens" in msg:
        return "Your message or attached file is too large for this model. Try a shorter prompt."
    return "I'm receiving high traffic right now. Please try again in a moment."


async def _prepare_groq_request(
    messages_history: list,
    model: str = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
):
    primary_model = settings.GROQ_MODEL or "openai/gpt-oss-20b"
    max_output_tokens = settings.MAX_OUTPUT_TOKENS or 4096

    model_mapping = {
        "meta-llama/llama-4-scout-17b-16e-instruct": primary_model,
        "qwen/qwen3-32b": primary_model,
        "qwen-3.6-27b": primary_model,
        "qwen/qwen3.6-27b": primary_model,
        "gpt-oss-120b": "openai/gpt-oss-120b",
        "openai/gpt-oss-120b": "openai/gpt-oss-120b",
        "openai/gpt-oss-20b": "openai/gpt-oss-20b",
        "llama-3.1-8b-instant": "groq/compound-mini",
        "groq/compound-mini": "groq/compound-mini",
        "groq/compound": "groq/compound",
        "allam-2-7b": "allam-2-7b"
    }

    resolved_model = model_mapping.get(model, primary_model) if model else primary_model
    trimmed_history = _trim_history(messages_history)
    latest_user_query = ""
    for m in reversed(trimmed_history):
        if m.get("role") == "user":
            latest_user_query = m.get("content") or m.get("message") or ""
            break

    has_images = False
    processed_messages = [{"role": "system", "content": system_prompt}]

    for msg in trimmed_history:
        role = msg.get("role")
        content = msg.get("content") or msg.get("message") or ""
        files = msg.get("files", [])

        images_in_msg = []
        text_context = ""

        if files:
            for file_info in files:
                file_type = file_info.get("file_type", "").lower()
                filename = file_info.get("filename", "")

                if file_type in {"png", "jpg", "jpeg", "webp"}:
                    saved_filename = file_info.get("saved_filename")
                    user_id_sub = ""
                    url_parts = file_info.get("file_url", "").split("/")
                    if len(url_parts) >= 2:
                        user_id_sub = url_parts[-2]
                        saved_filename = url_parts[-1]

                    if saved_filename:
                        file_path = ""
                        if user_id_sub and user_id_sub != "uploads":
                            file_path = os.path.join("uploads", user_id_sub, saved_filename)
                        if not file_path or not os.path.exists(file_path):
                            file_path = os.path.join("uploads", saved_filename)

                        if os.path.exists(file_path):
                            base64_image = encode_image_to_base64(file_path)
                            if base64_image:
                                mime_type = f"image/{file_type if file_type != 'jpg' else 'jpeg'}"
                                images_in_msg.append({
                                    "type": "image_url",
                                    "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
                                })
                                has_images = True
                else:
                    extracted_text = file_info.get("extracted_text", "")
                    if not extracted_text or extracted_text == "[Image File]":
                        saved_filename = file_info.get("saved_filename")
                        user_id_sub = ""
                        url_parts = file_info.get("file_url", "").split("/")
                        if len(url_parts) >= 2:
                            user_id_sub = url_parts[-2]
                            saved_filename = url_parts[-1]

                        if saved_filename:
                            file_path = ""
                            if user_id_sub and user_id_sub != "uploads":
                                file_path = os.path.join("uploads", user_id_sub, saved_filename)
                            if not file_path or not os.path.exists(file_path):
                                file_path = os.path.join("uploads", saved_filename)

                            if os.path.exists(file_path):
                                from services.file_service import extract_text_from_file
                                extracted_text = await extract_text_from_file(file_path)

                    if extracted_text and extracted_text != "[Image File]":
                        relevant_text = _retrieve_relevant_chunks(extracted_text, latest_user_query)
                        text_context += f"\n\n[Relevant excerpts from attached file: {filename}]\n{relevant_text}\n[End of file excerpts]\n"

        if images_in_msg and role == "user":
            message_content = [{"type": "text", "text": text_context + content}]
            message_content.extend(images_in_msg)
            processed_messages.append({"role": role, "content": message_content})
        else:
            processed_messages.append({"role": role, "content": text_context + content})

    if has_images and resolved_model not in {"openai/gpt-oss-20b", "groq/compound-mini"}:
        resolved_model = "groq/compound-mini"

    return resolved_model, processed_messages, max_output_tokens


async def stream_ai_response(
    messages_history: list,
    model: str = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
):
    """Async generator yielding text chunks from Groq with automatic fallback."""
    resolved_model, processed_messages, max_output_tokens = await _prepare_groq_request(
        messages_history, model=model, system_prompt=system_prompt
    )
    fallback_model = "groq/compound-mini"

    for attempt_model in ([resolved_model, fallback_model] if resolved_model != fallback_model else [resolved_model]):
        try:
            stream = await async_client.chat.completions.create(
                model=attempt_model,
                messages=processed_messages,
                temperature=0.7,
                max_tokens=max_output_tokens,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
            return
        except Exception as err:
            logger.warning("Groq stream failed for model '%s': %s", attempt_model, err)
            if attempt_model == fallback_model or resolved_model == fallback_model:
                yield _classify_groq_error(err)
                return


async def generate_ai_response(
    messages_history: list,
    model: str = None,
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
) -> str:
    try:
        resolved_model, processed_messages, max_output_tokens = await _prepare_groq_request(
            messages_history, model=model, system_prompt=system_prompt
        )
        try:
            completion = await async_client.chat.completions.create(
                model=resolved_model,
                messages=processed_messages,
                temperature=0.7,
                max_tokens=max_output_tokens
            )
            return completion.choices[0].message.content
        except Exception as primary_err:
            logger.warning("Primary model '%s' call failed: %s", resolved_model, primary_err)
            fallback_model = "groq/compound-mini"
            if resolved_model != fallback_model:
                logger.info("Attempting fallback model '%s'...", fallback_model)
                fallback_completion = await async_client.chat.completions.create(
                    model=fallback_model,
                    messages=processed_messages,
                    temperature=0.7,
                    max_tokens=max_output_tokens
                )
                return fallback_completion.choices[0].message.content
            raise primary_err

    except Exception as e:
        logger.error("LLM inference failed: %s", e)
        return _classify_groq_error(e)