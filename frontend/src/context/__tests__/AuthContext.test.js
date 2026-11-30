import { act } from "react";
import { createRoot } from "react-dom/client";
import { api } from "@/lib/api";
import { AuthProvider, useAuth } from "../AuthContext";

jest.mock("@/lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe("AuthContext.register", () => {
  it("never signs in or tries the login endpoint, so new and existing addresses look the same", async () => {
    api.get.mockRejectedValue(new Error("401"));
    api.post.mockImplementation((path) => (path === "/auth/register" ? Promise.resolve({ status: 202, data: { ok: true } }) : Promise.reject(new Error("401"))));
    let auth;
    const Probe = () => {
      auth = useAuth();
      return null;
    };
    const root = createRoot(document.createElement("div"));
    await act(async () => {
      root.render(<AuthProvider><Probe /></AuthProvider>);
    });
    api.post.mockClear();

    let result;
    await act(async () => {
      result = await auth.register("someone@example.org", "a-long-password");
    });

    expect(result).toBeNull();
    expect(api.post.mock.calls).toEqual([["/auth/register", { email: "someone@example.org", password: "a-long-password" }]]);
    expect(auth.user).toBe(false);
    act(() => root.unmount());
  });
});
