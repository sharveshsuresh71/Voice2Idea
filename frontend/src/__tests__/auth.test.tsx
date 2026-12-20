import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../hooks/useAuth";
import AuthPage from "../pages/AuthPage";
import { api, ApiError } from "../services/api";

function renderAt(path: string) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/studio" element={<p>Studio home</p>} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

beforeEach(() => vi.restoreAllMocks());

describe("authentication page", () => {
  it("shows the server message when credentials are wrong", async () => {
    vi.spyOn(api, "login").mockRejectedValue(new ApiError(401, "Invalid email or password"));
    renderAt("/login");

    await userEvent.type(screen.getByLabelText("Email"), "student@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "wrongpass1");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password");
    expect(localStorage.getItem("via_token")).toBeNull();
  });

  it("stores the token and opens the studio on successful sign-in", async () => {
    vi.spyOn(api, "login").mockResolvedValue({
      access_token: "tok",
      user: { id: "u1", email: "student@example.com", display_name: "" },
    });
    renderAt("/login");

    await userEvent.type(screen.getByLabelText("Email"), "student@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "password123");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Studio home")).toBeInTheDocument();
    expect(localStorage.getItem("via_token")).toBe("tok");
  });

  it("registers with a name and enforces the minimum password length in the browser", async () => {
    const register = vi.spyOn(api, "register").mockResolvedValue({
      access_token: "tok2",
      user: { id: "u2", email: "new@example.com", display_name: "Ada" },
    });
    renderAt("/register");

    await userEvent.type(screen.getByLabelText("Name"), "Ada");
    await userEvent.type(screen.getByLabelText("Email"), "new@example.com");
    const password = screen.getByLabelText("Password");
    expect(password).toHaveAttribute("minlength", "8");
    await userEvent.type(password, "password123");
    await userEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() => expect(register).toHaveBeenCalledWith("new@example.com", "password123", "Ada"));
    expect(await screen.findByText("Studio home")).toBeInTheDocument();
  });
});
