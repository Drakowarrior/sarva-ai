import { useEffect, useRef } from "react";

export default function useAutoScroll(dependency) {
  const ref = useRef();

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const parent = el.parentElement;
    if (!parent) {
      el.scrollIntoView({ behavior: "auto" });
      return;
    }
    const distanceFromBottom = parent.scrollHeight - parent.scrollTop - parent.clientHeight;
    if (distanceFromBottom < 140) {
      el.scrollIntoView({ behavior: "auto" });
    }
  }, [dependency]);

  return ref;
}