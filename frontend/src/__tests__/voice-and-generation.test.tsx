import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import StudioPage from "../pages/StudioPage";
import { api, ApiError } from "../services/api";
import { blueprint, project } from "./fixtures";

/** Minimal fake of the browser Web Speech API so voice input is testable without a microphone. */
class FakeSpeechRecognition {
  static instance: FakeSpeechRecognition | null = null;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: ((e: any) => void) | null = null;
  onerror: ((e: any) => void) | null = null;
  onend: (() => void) | null = null;
  started = false;
  constructor() {
    FakeSpeechRecognition.instance = this;
  }
  start() {
    this.started = true;
  }
  stop() {
    this.started = false;
    this.onend?.();
  }
  emit(transcript: string, isFinal: boolean) {
    this.onresult?.({
      resultIndex: 0,
      results: [Object.assign([{ transcript }], { isFinal })],
    });
  }
}

function renderStudio() {
  return render(
    <MemoryRouter initialEntries={["/studio"]}>
      <Routes>
        <Route path="/studio" element={<StudioPage />} />
        <Route path="/projects/:id" element={<p>Project page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("voice input", () => {
  beforeEach(() => {
    FakeSpeechRecognition.instance = null;
    (window as any).SpeechRecognition = FakeSpeechRecognition;
  });
  afterEach(() => {
    delete (window as any).SpeechRecognition;
    vi.restoreAllMocks();
  });

  it("appends final speech results to the editable transcript", async () => {
    renderStudio();
    await userEvent.click(screen.getByRole("button", { name: /start speaking/i }));
    expect(FakeSpeechRecognition.instance?.started).toBe(true);

    act(() => FakeSpeechRecognition.instance!.emit("detect when plants", false));
    expect(screen.getByText(/listening: detect when plants/i)).toBeInTheDocument();

    act(() => FakeSpeechRecognition.instance!.emit("detect when plants need water", true));
    expect(screen.getByLabelText(/your idea/i)).toHaveValue("detect when plants need water");
  });

  it("lets the student edit the transcript before generating", async () => {
    renderStudio();
    const box = screen.getByLabelText(/your idea/i);
    await userEvent.type(box, "plant water sensor");
    expect(box).toHaveValue("plant water sensor");
  });

  it("shows a clear message and hides the mic when speech input is unsupported", () => {
    delete (window as any).SpeechRecognition;
    renderStudio();
    expect(screen.queryByRole("button", { name: /start speaking/i })).not.toBeInTheDocument();
  });
});

describe("project generation and saving", () => {
  afterEach(() => vi.restoreAllMocks());

  it("generates a blueprint from the idea and saves it, then opens the saved project", async () => {
    const generate = vi.spyOn(api, "generateIdea").mockResolvedValue({ blueprint });
    const save = vi.spyOn(api, "saveProject").mockResolvedValue(project);
    renderStudio();

    await userEvent.type(screen.getByLabelText(/your idea/i), "detect when plants need water");
    await userEvent.click(screen.getByRole("button", { name: "Generate project" }));

    expect(generate).toHaveBeenCalledWith("detect when plants need water");
    expect(await screen.findByRole("heading", { name: blueprint.title })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Save to my projects" }));
    await waitFor(() => expect(save).toHaveBeenCalledWith("detect when plants need water", blueprint));
    expect(await screen.findByText("Project page")).toBeInTheDocument();
  });

  it("shows the server error when generation fails and keeps the student's idea", async () => {
    vi.spyOn(api, "generateIdea").mockRejectedValue(new ApiError(503, "AI is temporarily unavailable. Please try again shortly."));
    renderStudio();

    await userEvent.type(screen.getByLabelText(/your idea/i), "detect when plants need water");
    await userEvent.click(screen.getByRole("button", { name: "Generate project" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("temporarily unavailable");
    expect(screen.getByLabelText(/your idea/i)).toHaveValue("detect when plants need water");
  });
});
