import { useCallback, useRef, useState } from "react";

// Minimal typing for the Web Speech API (not in lib.dom for all browsers).
interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((e: any) => void) | null;
  onerror: ((e: any) => void) | null;
  onend: (() => void) | null;
}

function getCtor(): (new () => SpeechRecognitionLike) | null {
  const w = window as any;
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/**
 * Browser speech-to-text. Where unsupported (e.g. some Firefox builds), `supported` is false
 * and the UI should fall back to typing. A server Whisper fallback can be added later.
 */
export function useSpeech(lang = "en-US") {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const supported = getCtor() !== null;

  const start = useCallback(
    (onText: (text: string, isFinal: boolean) => void) => {
      const Ctor = getCtor();
      if (!Ctor) {
        setError("Voice input is not supported in this browser. Please type your idea instead.");
        return;
      }
      setError(null);
      const rec = new Ctor();
      rec.lang = lang;
      rec.continuous = true;
      rec.interimResults = true;
      rec.onresult = (e: any) => {
        let text = "";
        let final = false;
        for (let i = e.resultIndex; i < e.results.length; i++) {
          text += e.results[i][0].transcript;
          if (e.results[i].isFinal) final = true;
        }
        onText(text, final);
      };
      rec.onerror = (e: any) => {
        setError(e.error === "not-allowed" ? "Microphone permission was denied." : "Voice input stopped unexpectedly.");
        setListening(false);
      };
      rec.onend = () => setListening(false);
      recRef.current = rec;
      rec.start();
      setListening(true);
    },
    [lang],
  );

  const stop = useCallback(() => {
    recRef.current?.stop();
    setListening(false);
  }, []);

  return { supported, listening, error, start, stop };
}
