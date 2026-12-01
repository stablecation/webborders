import { act } from "react";
import { createRoot } from "react-dom/client";
import { api } from "@/lib/api";
import { AuthProvider, useAuth } from "../AuthContext";

jest.mock("@/lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

describe("AuthContext", () => {
  it("marks an expired session as signed out", async () => {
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
    expect(api.post).toHaveBeenCalledWith("/auth/refresh");
    expect(auth.user).toBe(false);
    act(() => root.unmount());
  });
});
