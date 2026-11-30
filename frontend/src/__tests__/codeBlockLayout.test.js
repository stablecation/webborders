import { act } from "react";
import { createRoot } from "react-dom/client";
import { CodeBlock } from "@/components/common/CodeBlock";

test("long keys wrap and long commands scroll within their own block without changing the text", () => {
  const oldActEnvironment = global.IS_REACT_ACT_ENVIRONMENT;
  global.IS_REACT_ACT_ENVIRONMENT = true;
  const host = document.createElement("div");
  document.body.appendChild(host);
  const root = createRoot(host);
  const secret = "test-example-" + "x".repeat(180);
  const command = "example --key " + secret;
  try {
    act(() => root.render(<><CodeBlock code={secret} language="secret" /><CodeBlock code={command} /></>));
    const [keyBlock, commandBlock] = host.querySelectorAll("pre");
    expect(keyBlock.classList.contains("break-all")).toBe(true);
    expect(keyBlock.classList.contains("whitespace-pre-wrap")).toBe(true);
    expect(commandBlock.classList.contains("overflow-x-auto")).toBe(true);
    expect(commandBlock.classList.contains("max-w-full")).toBe(true);
    expect(commandBlock.textContent).toBe(command);
    expect(keyBlock.textContent).toBe(secret);
    expect(host.querySelectorAll("button").length).toBe(2);
  } finally {
    act(() => root.unmount());
    host.remove();
    global.IS_REACT_ACT_ENVIRONMENT = oldActEnvironment;
  }
});
