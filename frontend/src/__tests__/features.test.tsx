import { describe, expect, it, vi, afterEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import StudioPage from "../pages/StudioPage";
import LabPage from "../pages/LabPage";
import { api } from "../services/api";
import { blueprint } from "./fixtures";

afterEach(() => {
  vi.restoreAllMocks();
  delete (window as any).SpeechRecognition;
});

class FakeRec {
  static last: FakeRec | null = null;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: ((e: any) => void) | null = null;
  onerror: ((e: any) => void) | null = null;
  onend: (() => void) | null = null;
  constructor() { FakeRec.last = this; }
  start() {}
  stop() { this.onend?.(); }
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

describe("multilingual voice input", () => {
  it("offers Tamil and Hindi and records in the selected language", async () => {
    (window as any).SpeechRecognition = FakeRec;
    vi.spyOn(api, "languages").mockResolvedValue({
      languages: { "en-US": "English", "ta-IN": "Tamil", "hi-IN": "Hindi" },
    });
    renderStudio();
    const select = await screen.findByLabelText("Speech language");
    await userEvent.selectOptions(select, "ta-IN");
    await userEvent.click(screen.getByRole("button", { name: /start speaking/i }));
    expect(FakeRec.last?.lang).toBe("ta-IN");
  });
});

describe("English translation of a typed or spoken idea", () => {
  it("translates with the translation server (auto-detected) and can use the English text", async () => {
    vi.spyOn(api, "languages").mockResolvedValue({ languages: { "ta-IN": "Tamil", "en-US": "English" } });
    vi.spyOn(api, "translate").mockResolvedValue({
      english_idea: "A plant watering alarm",
      original_text: "செடி தண்ணீர் அலாரம்",
      detected_language: "ta",
      engine: "libretranslate",
      original_meaning: "",
    });
    renderStudio();
    await userEvent.type(screen.getByLabelText(/your idea/i), "செடி தண்ணீர் அலாரம்");
    await userEvent.click(screen.getByRole("button", { name: "Explain in English" }));
    expect(await screen.findByText("A plant watering alarm")).toBeInTheDocument();
    expect(screen.getByText("ta")).toBeInTheDocument(); // detected language shown
    await userEvent.click(screen.getByRole("button", { name: "Use English idea" }));
    expect(screen.getByLabelText(/your idea/i)).toHaveValue("A plant watering alarm");
  });
});

describe("conversational corrections", () => {
  it("applies a typed correction to the generated blueprint and shows what changed", async () => {
    vi.spyOn(api, "generateIdea").mockResolvedValue({ blueprint });
    const refine = vi.spyOn(api, "refineBlueprint").mockResolvedValue({
      blueprint: { ...blueprint, materials: ["Soil sensor", "Buzzer"] },
      changes_summary: "Added a buzzer.",
    });
    renderStudio();
    await userEvent.type(screen.getByLabelText(/your idea/i), "detect when plants need water");
    await userEvent.click(screen.getByRole("button", { name: "Generate project" }));
    await screen.findByRole("heading", { name: blueprint.title });

    await userEvent.type(screen.getByLabelText("Correction"), "add a buzzer");
    await userEvent.click(screen.getByRole("button", { name: "Apply correction" }));

    await waitFor(() => expect(refine).toHaveBeenCalledWith(blueprint, "add a buzzer", "en-US"));
    expect(await screen.findByText("Buzzer")).toBeInTheDocument();
    expect(screen.getByText(/Added a buzzer/)).toBeInTheDocument();
  });

  it("shows the circuit diagram and numbered construction steps when present", async () => {
    vi.spyOn(api, "generateIdea").mockResolvedValue({
      blueprint: { ...blueprint, diagram: "[Sensor] -> [ESP32] -> [LED]", construction_steps: ["Wire the sensor to A0"] },
    });
    renderStudio();
    await userEvent.type(screen.getByLabelText(/your idea/i), "detect when plants need water");
    await userEvent.click(screen.getByRole("button", { name: "Generate project" }));
    expect(await screen.findByText("[Sensor] -> [ESP32] -> [LED]")).toBeInTheDocument();
    expect(screen.getByText("Wire the sensor to A0")).toBeInTheDocument();
  });
});

describe("STEM Lab", () => {
  it("runs a simulation, draws the chart and labels it as an estimate", async () => {
    vi.spyOn(api, "simulate").mockResolvedValue({
      series: [{ name: "temperature", points: [{ x: 0, y: 20 }, { x: 5, y: 60 }] }],
      summary: "Temperature rises steadily.",
      assumptions: ["No heat loss"],
      x_label: "time (s)",
      y_label: "temperature (°C)",
      disclaimer: "Simulated estimate from an AI model, not a physical measurement.",
    });
    render(<MemoryRouter><LabPage /></MemoryRouter>);
    await userEvent.click(screen.getByRole("button", { name: "Run simulation" }));
    expect(await screen.findByText("Temperature rises steadily.")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /temperature \(°C\) against time \(s\)/ })).toBeInTheDocument();
    expect(screen.getByText(/not a physical measurement/)).toBeInTheDocument();
  });

  it("changing a variable and re-running sends the new value", async () => {
    const sim = vi.spyOn(api, "simulate").mockResolvedValue({
      series: [{ name: "s", points: [{ x: 0, y: 0 }, { x: 1, y: 1 }] }],
      summary: "ok", assumptions: [], x_label: "t", y_label: "y", disclaimer: "d",
    });
    render(<MemoryRouter><LabPage /></MemoryRouter>);
    const slider = screen.getByLabelText("Variable 1 value");
    fireEvent.change(slider, { target: { value: "800" } });
    await userEvent.click(screen.getByRole("button", { name: "Run simulation" }));
    await waitFor(() => expect(sim).toHaveBeenCalled());
    expect(sim.mock.calls[0][0].variables).toEqual({ "power (W)": 800 });
  });

  it("compares expected and actual points and explains the result", async () => {
    vi.spyOn(api, "compare").mockResolvedValue({
      match_score: 72,
      differences: ["Readings flatten after 3 s"],
      likely_causes: ["Sensor saturation"],
      explanation: "The sensor reached its upper limit.",
      next_experiment: "Repeat at a lower power setting.",
    });
    render(<MemoryRouter><LabPage /></MemoryRouter>);
    await userEvent.click(screen.getByRole("button", { name: "Compare results" }));
    expect(await screen.findByText("Match score: 72/100")).toBeInTheDocument();
    expect(screen.getByText("Sensor saturation")).toBeInTheDocument();
    expect(screen.getByText("Repeat at a lower power setting.")).toBeInTheDocument();
  });

  it("shows a clear message when the AI is unavailable", async () => {
    const { ApiError } = await import("../services/api");
    vi.spyOn(api, "compare").mockRejectedValue(new ApiError(503, "AI is temporarily unavailable. Please try again shortly."));
    render(<MemoryRouter><LabPage /></MemoryRouter>);
    await userEvent.click(screen.getByRole("button", { name: "Compare results" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("temporarily unavailable");
  });
});
