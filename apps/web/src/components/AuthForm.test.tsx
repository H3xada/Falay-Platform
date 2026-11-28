import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthForm } from "./AuthForm";

const signIn = vi.fn();
const register = vi.fn();
vi.mock("@/lib/session", () => ({ useSession: () => ({ signIn, register }) }));

function fill(email: string, password: string) {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
}

beforeEach(() => {
  signIn.mockReset();
  register.mockReset();
});

describe("AuthForm", () => {
  it("signs in and calls onDone on success", async () => {
    signIn.mockResolvedValue(null);
    const onDone = vi.fn();
    render(<AuthForm onDone={onDone} />);
    fill("sara@example.test", "correct horse battery");
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(signIn).toHaveBeenCalledWith("sara@example.test", "correct horse battery");
  });

  it("shows the server's generic failure message", async () => {
    signIn.mockResolvedValue({ code: "UNAUTHENTICATED", message: "Email or password is incorrect", fields: [] });
    render(<AuthForm onDone={vi.fn()} />);
    fill("sara@example.test", "wrong");
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Email or password is incorrect");
  });

  it("switches to registration and attaches field errors to the right input", async () => {
    register.mockResolvedValue({
      code: "VALIDATION_ERROR",
      message: "bad",
      fields: [{ field: "password", message: "Password must be at least 12 characters" }],
    });
    render(<AuthForm onDone={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Create an account" }));
    fill("new@example.test", "short");
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    const password = screen.getByLabelText("Password");
    await vi.waitFor(() => expect(password).toHaveAttribute("aria-invalid", "true"));
    expect(password).toHaveAccessibleDescription("Password must be at least 12 characters");
  });
});
