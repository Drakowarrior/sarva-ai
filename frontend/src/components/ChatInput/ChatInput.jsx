import { useState, useRef, useEffect } from "react";
import { FiSend, FiX, FiFileText, FiImage, FiMic, FiSquare } from "react-icons/fi";
import api from "../../services/api";
import { useChat } from "../../context/ChatContext";
import { useSession } from "../../context/SessionContext";
import FileUploader from "../FileUploader/FileUploader";

function ChatInput() {
  const [text, setText] = useState("");
  const textareaRef = useRef(null);

  const {
    sendChatMessage,
    attachedFiles,
    setAttachedFiles,
    loading,
    stopGenerating
  } = useChat();

  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef(null);

  const toggleRecording = async () => {
    if (isRecording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks, { type: "audio/webm" });
        const formData = new FormData();
        formData.append("file", blob, "voice.webm");
        try {
          const res = await api.post("/transcribe", formData, {
            headers: { "Content-Type": "multipart/form-data" },
          });
          if (res.data?.success && res.data?.text) {
            setText((prev) => (prev ? `${prev} ${res.data.text}` : res.data.text));
          }
        } catch {
          // ignore transcription failure
        }
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
    } catch {
      setIsRecording(false);
    }
  };

  const {
    currentSession,
    createSession
  } = useSession();

  // Auto-adjust height of textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [text]);

  const handleSend = async (e) => {
    if (e) e.preventDefault();
    if (!text.trim() && !attachedFiles.length) return;
    if (loading) return;

    let targetSessionId = currentSession;
    
    // Auto-create session if none is active
    if (!targetSessionId) {
      const sessionTitle = text.trim().slice(0, 30) || "New Chat";
      const newSess = await createSession(sessionTitle);
      targetSessionId = newSess.session_id;
    }

    await sendChatMessage(targetSessionId, text);
    setText("");
    
    // Focus back on input
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const removeAttachment = (fileId) => {
    setAttachedFiles((prev) => prev.filter((f) => f.file_id !== fileId));
  };

  return (
    <div className="chat-input-wrapper">
      <form onSubmit={handleSend} className="chat-input-container">
        {/* Attachment Queue Previews */}
        {attachedFiles.length > 0 && (
          <div className="upload-preview-container">
            {attachedFiles.map((file) => {
              const isImage = ["png", "jpg", "jpeg", "webp"].includes(file.file_type?.toLowerCase());
              return (
                <div key={file.file_id} className="upload-bubble">
                  {isImage ? <FiImage style={{ color: "var(--accent)" }} /> : <FiFileText style={{ color: "var(--accent)" }} />}
                  <span>{file.filename}</span>
                  <button
                    type="button"
                    className="upload-bubble-remove"
                    onClick={() => removeAttachment(file.file_id)}
                  >
                    <FiX />
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {/* Text Input Row */}
        <div className="chat-input-textarea-row">
          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={currentSession ? "Ask SARVA AI... (Shift+Enter for new line)" : "Type to start a new chat..."}
            disabled={loading}
          />
        </div>

        {/* Action Row */}
        <div className="chat-input-actions">
          <div className="chat-input-btn-group">
            <FileUploader />
            <button
              type="button"
              className={`mic-btn ${isRecording ? "recording" : ""}`}
              onClick={toggleRecording}
              disabled={loading}
              title={isRecording ? "Stop recording" : "Voice input (Whisper)"}
              style={{
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                width: "34px",
                height: "34px",
                borderRadius: "8px",
                border: "1px solid var(--border)",
                background: isRecording ? "rgba(239, 68, 68, 0.15)" : "transparent",
                color: isRecording ? "#ef4444" : "var(--text-secondary)",
                cursor: "pointer",
              }}
            >
              <FiMic size={16} />
            </button>
          </div>

          {loading ? (
            <button
              type="button"
              className="send-btn"
              onClick={stopGenerating}
              title="Stop generating (Esc)"
            >
              <FiSquare size={14} />
              <span>Stop</span>
            </button>
          ) : (
            <button
              type="submit"
              className="send-btn"
              disabled={!text.trim() && !attachedFiles.length}
            >
              <FiSend />
              <span>Send</span>
            </button>
          )}
        </div>
      </form>
    </div>
  );
}

export default ChatInput;