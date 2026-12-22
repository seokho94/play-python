import ReactMarkdown from "react-markdown";

/** 목표·개념·도입 이야기. HTML 태그는 렌더하지 않는다(react-markdown 기본값). */
export function Markdown({ text }: { text: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown>{text}</ReactMarkdown>
    </div>
  );
}
