"use client";

import { useEffect, useRef, useState } from "react";
import {
  Activity,
  Check,
  ChevronDown,
  Mic,
  Play,
  RotateCcw,
  ShieldCheck,
  Square,
  UserRound,
  Volume2,
  X,
} from "lucide-react";

import { sendVoiceCommand, VoiceMetadata } from "@/lib/voice/api-client";
import { encodeWav } from "@/lib/voice/wav-encoder";

type AssistantStatus =
  | "idle"
  | "listening"
  | "processing"
  | "success"
  | "unauthorized"
  | "error";

interface Conversation {
  id: number;
  question: string;
  response?: string;
  metadata?: VoiceMetadata;
  audio?: Blob | null;
}

export function VoiceCommand() {
  const [status, setStatus] =
    useState<AssistantStatus>("idle");

  const [error, setError] =
    useState<string | null>(null);

  const [conversation, setConversation] =
    useState<Conversation[]>([]);

  const [currentQuestion, setCurrentQuestion] =
    useState("");

  const [recordingTime, setRecordingTime] =
    useState(0);

  const mediaRecorderRef =
    useRef<MediaRecorder | null>(null);

  const mediaStreamRef =
    useRef<MediaStream | null>(null);

  const audioChunksRef =
    useRef<Blob[]>([]);

  const timerRef =
    useRef<NodeJS.Timeout | null>(null);

  const audioRef =
    useRef<HTMLAudioElement | null>(null);

  /*
   * Clean up microphone and timers.
   */
  useEffect(() => {
    return () => {
      stopTimer();
      stopMicrophone();
    };
  }, []);

  function stopTimer() {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  function stopMicrophone() {
    if (mediaStreamRef.current) {
      mediaStreamRef.current
        .getTracks()
        .forEach((track) => track.stop());

      mediaStreamRef.current = null;
    }
  }

  /*
   * Convert browser microphone recording into
   * mono 16 kHz PCM WAV.
   */
  async function convertTo16kWav(
    recordedBlob: Blob
  ): Promise<Blob> {
    const arrayBuffer =
      await recordedBlob.arrayBuffer();

    const AudioContextClass =
      window.AudioContext ||
      (
        window as typeof window & {
          webkitAudioContext?: typeof AudioContext;
        }
      ).webkitAudioContext;

    if (!AudioContextClass) {
      throw new Error(
        "Your browser does not support audio processing."
      );
    }

    const audioContext =
      new AudioContextClass();

    try {
      const decoded =
        await audioContext.decodeAudioData(
          arrayBuffer.slice(0)
        );

      const targetSampleRate = 16000;

      /*
       * Mix all input channels into mono.
       */
      const monoBuffer =
        audioContext.createBuffer(
          1,
          decoded.length,
          decoded.sampleRate
        );

      const monoData =
        monoBuffer.getChannelData(0);

      for (
        let channel = 0;
        channel < decoded.numberOfChannels;
        channel++
      ) {
        const channelData =
          decoded.getChannelData(channel);

        for (
          let i = 0;
          i < decoded.length;
          i++
        ) {
          monoData[i] +=
            channelData[i] /
            decoded.numberOfChannels;
        }
      }

      /*
       * Resample to exactly 16 kHz.
       */
      const targetLength = Math.ceil(
        decoded.duration * targetSampleRate
      );

      const offlineContext =
        new OfflineAudioContext(
          1,
          targetLength,
          targetSampleRate
        );

      const source =
        offlineContext.createBufferSource();

      source.buffer = monoBuffer;
      source.connect(
        offlineContext.destination
      );
      source.start(0);

      const rendered =
        await offlineContext.startRendering();

      const samples =
        rendered.getChannelData(0);

      const wav =
        encodeWav(
          samples,
          targetSampleRate
        );

      return wav.blob;
    } finally {
      await audioContext.close();
    }
  }

  /*
   * Start recording.
   */
  async function startRecording() {
    setError(null);

    try {
      if (
        !navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia
      ) {
        throw new Error(
          "Microphone access is not supported by this browser."
        );
      }

      const stream =
        await navigator.mediaDevices.getUserMedia({
          audio: {
            channelCount: 1,
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });

      mediaStreamRef.current = stream;

      const recorder =
        new MediaRecorder(stream);

      mediaRecorderRef.current = recorder;
      audioChunksRef.current = [];

      recorder.ondataavailable = (
        event
      ) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(
            event.data
          );
        }
      };

      recorder.onstop = async () => {
        stopTimer();
        stopMicrophone();

        const recordedBlob =
          new Blob(
            audioChunksRef.current,
            {
              type:
                recorder.mimeType ||
                "audio/webm",
            }
          );

        await processRecording(
          recordedBlob
        );
      };

      recorder.start();

      setRecordingTime(0);
      setStatus("listening");

      timerRef.current =
        setInterval(() => {
          setRecordingTime(
            (current) => current + 1
          );
        }, 1000);
    } catch (err) {
      stopTimer();
      stopMicrophone();

      const message =
        err instanceof Error
          ? err.message
          : "Unable to access microphone.";

      setError(
        message.includes("Permission")
          ? "Microphone permission was denied."
          : message
      );

      setStatus("error");
    }
  }

  /*
   * Stop recording.
   */
  function stopRecording() {
    const recorder =
      mediaRecorderRef.current;

    if (
      recorder &&
      recorder.state !== "inactive"
    ) {
      recorder.stop();
    }
  }

  /*
   * Convert, send and play backend response.
   */
  async function processRecording(
    recordedBlob: Blob
  ) {
    if (!recordedBlob.size) {
      setError(
        "No audio was recorded. Please try again."
      );
      setStatus("error");
      return;
    }

    try {
      setStatus("processing");

      const wavBlob =
        await convertTo16kWav(
          recordedBlob
        );

      if (wavBlob.size < 1000) {
        throw new Error(
          "The recording was too short."
        );
      }

      /*
       * For now we don't know the transcription
       * until the backend returns it.
       */
      const question =
        `Voice request (${formatTime(
          recordingTime
        )})`;

      setCurrentQuestion(question);

      const result =
        await sendVoiceCommand(
          wavBlob
        );

      const metadata =
        result.metadata;

      const actualQuestion =
        metadata.question ||
        question;

      const actualResponse =
        metadata.response;

      /*
       * Unauthorized response.
       */
      if (
        metadata.authenticated === false ||
        metadata.authorized === false
      ) {
        setStatus("unauthorized");

        setConversation((items) => [
          ...items,
          {
            id: Date.now(),
            question: actualQuestion,
            response:
              actualResponse ||
              "You are not authorized to access this resource.",
            metadata,
            audio: result.audio,
          },
        ]);

        if (result.audio) {
          playAudio(result.audio);
        }

        return;
      }

      /*
       * Successful response.
       */
      setStatus("success");

      setConversation((items) => [
        ...items,
        {
          id: Date.now(),
          question: actualQuestion,
          response:
            actualResponse ||
            "The assistant returned an audio response.",
          metadata,
          audio: result.audio,
        },
      ]);

      if (result.audio) {
        playAudio(result.audio);
      }
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Something went wrong while processing your voice.";

      setError(message);
      setStatus("error");
    }
  }

  /*
   * Play Piper audio returned by backend.
   */
  function playAudio(blob: Blob) {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }

    const url =
      URL.createObjectURL(blob);

    const audio =
      new Audio(url);

    audioRef.current = audio;

    audio.onended = () => {
      URL.revokeObjectURL(url);

      if (audioRef.current === audio) {
        audioRef.current = null;
      }
    };

    audio.play().catch(() => {
      /*
       * Browser autoplay restrictions can prevent
       * automatic playback. The replay button remains
       * available through the conversation UI.
       */
    });
  }

  function replayAudio(
    blob?: Blob | null
  ) {
    if (!blob) return;

    playAudio(blob);
  }

  function handleMainButton() {
    if (status === "listening") {
      stopRecording();
      return;
    }

    if (
      status === "processing"
    ) {
      return;
    }

    startRecording();
  }

  function formatTime(seconds: number) {
    const minutes =
      Math.floor(seconds / 60);

    const remaining =
      seconds % 60;

    return `${String(minutes).padStart(
      2,
      "0"
    )}:${String(remaining).padStart(
      2,
      "0"
    )}`;
  }

  function getStatusText() {
    switch (status) {
      case "listening":
        return "Listening...";

      case "processing":
        return "Thinking...";

      case "success":
        return "Ready";

      case "unauthorized":
        return "Access denied";

      case "error":
        return "Something went wrong";

      default:
        return "Ready when you are";
    }
  }

  function getStatusDescription() {
    switch (status) {
      case "listening":
        return "I'm listening to your request";

      case "processing":
        return "Verifying your voice and processing your request";

      case "success":
        return "Your secure response is ready";

      case "unauthorized":
        return "Your voice was recognized, but access was denied";

      case "error":
        return error || "Please try again";

      default:
        return "Tap the microphone and speak naturally";
    }
  }

  const latest =
    conversation[
      conversation.length - 1
    ];

  return (
    <main className="voice-app">
      {/* Background */}
      <div className="voice-background background-a" />
      <div className="voice-background background-b" />

      {/* Header */}
      <header className="voice-header">
        <div className="voice-brand">
          <div className="brand-symbol">
            <ShieldCheck
              size={20}
              strokeWidth={2}
            />
          </div>

          <div>
            <div className="brand-title">
              V3 / VOICE
            </div>

            <div className="brand-caption">
              Secure AI assistant
            </div>
          </div>
        </div>

        <div className="header-right">
          <div className="private-status">
            <span />
            <ShieldCheck size={14} />
            Private session
          </div>

          <button
            className="profile-button"
            type="button"
          >
            <UserRound size={15} />
            <span>Assistant</span>
            <ChevronDown size={14} />
          </button>
        </div>
      </header>

      {/* Main */}
      <section className="voice-main">

        {/* Hero */}
        <div className="voice-hero">
          <div className="hero-label">
            <Activity size={14} />
            COMPANY INTELLIGENCE
          </div>

          <h1>
            Speak naturally.
            <span>Get secure answers.</span>
          </h1>

          <p>
            Your voice identifies you. Your
            permissions protect the data.
            Your assistant delivers the answer.
          </p>
        </div>

        {/* Voice Orb */}
        <section
          className={`voice-control ${
            status === "listening"
              ? "voice-control-listening"
              : ""
          } ${
            status === "processing"
              ? "voice-control-processing"
              : ""
          }`}
        >
          <div className="orb orb-outer" />
          <div className="orb orb-middle" />
          <div className="orb orb-inner" />

          {status === "listening" && (
            <>
              <div className="pulse-ring pulse-one" />
              <div className="pulse-ring pulse-two" />
              <div className="pulse-ring pulse-three" />
            </>
          )}

          <button
            className="main-mic"
            onClick={handleMainButton}
            disabled={
              status === "processing"
            }
            aria-label={
              status === "listening"
                ? "Stop recording"
                : "Start voice command"
            }
          >
            {status === "listening" ? (
              <Square
                size={27}
                fill="currentColor"
              />
            ) : status === "processing" ? (
              <Activity
                size={32}
                className="processing-icon"
              />
            ) : (
              <Mic
                size={34}
                strokeWidth={1.7}
              />
            )}
          </button>

          <div className="voice-state">
            <div className="voice-state-title">
              {getStatusText()}
            </div>

            <div className="voice-state-description">
              {getStatusDescription()}
            </div>
          </div>

          {status === "listening" && (
            <div className="recording-info">
              <div className="recording-dot" />
              <span>
                {formatTime(recordingTime)}
              </span>
            </div>
          )}

          {status === "listening" && (
            <div className="voice-wave">
              {Array.from({
                length: 19,
              }).map((_, index) => (
                <span
                  key={index}
                  style={{
                    animationDelay: `${
                      index * 0.045
                    }s`,
                  }}
                />
              ))}
            </div>
          )}
        </section>

        {/* Error */}
        {error && (
          <div className="error-card">
            <div className="error-icon">
              <X size={17} />
            </div>

            <div>
              <strong>
                Voice response unavailable
              </strong>

              <p>{error}</p>
            </div>

            <button
              type="button"
              onClick={() => {
                setError(null);
                setStatus("idle");
              }}
            >
              <RotateCcw size={15} />
              Retry
            </button>
          </div>
        )}

        {/* Latest response */}
        {latest && (
          <section className="conversation-card">

            <div className="conversation-top">
              <div className="conversation-label">
                Latest exchange
              </div>

              <div className="conversation-live">
                <span />
                Live
              </div>
            </div>

            <div className="question-block">
              <div className="message-label">
                YOU ASKED
              </div>

              <div className="question">
                {latest.question}
              </div>
            </div>

            <div className="response-block">
              <div className="response-header">
                <div className="message-label">
                  V3 RESPONSE
                </div>

                {latest.audio && (
                  <button
                    className="replay-button"
                    type="button"
                    onClick={() =>
                      replayAudio(
                        latest.audio
                      )
                    }
                  >
                    <Play
                      size={13}
                      fill="currentColor"
                    />
                    Replay
                  </button>
                )}
              </div>

              <div className="response-text">
                {latest.response}
              </div>

              {latest.audio && (
                <div className="audio-indicator">
                  <Volume2 size={15} />

                  <div className="audio-bars">
                    {Array.from({
                      length: 18,
                    }).map((_, index) => (
                      <span
                        key={index}
                        style={{
                          height:
                            `${8 + ((index * 7) % 15)}px`,
                        }}
                      />
                    ))}
                  </div>

                  <span>
                    Piper voice response
                  </span>
                </div>
              )}
            </div>
          </section>
        )}

        {/* Security metadata */}
        {latest?.metadata && (
          <section className="security-panel">

            <div className="security-heading">
              <ShieldCheck size={15} />
              Voice security
            </div>

            <div className="security-grid">

              <SecurityItem
                label="Speaker"
                value={
                  latest.metadata.authenticated
                    ? "Verified"
                    : "Not verified"
                }
                success={
                  latest.metadata.authenticated ===
                  true
                }
              />

              <SecurityItem
                label="Access"
                value={
                  latest.metadata.authorized
                    ? "Granted"
                    : "Denied"
                }
                success={
                  latest.metadata.authorized ===
                  true
                }
              />

              <SecurityItem
                label="Identity"
                value={
                  latest.metadata.name ||
                  latest.metadata.employee_id ||
                  "Unknown"
                }
                success={
                  !!latest.metadata.name ||
                  !!latest.metadata.employee_id
                }
              />

              <SecurityItem
                label="Role"
                value={
                  latest.metadata.role ||
                  "—"
                }
                success={
                  !!latest.metadata.role
                }
              />

              {typeof latest.metadata.similarity ===
                "number" && (
                <SecurityItem
                  label="Voice match"
                  value={`${formatSimilarity(
                    latest.metadata.similarity
                  )}%`}
                  success={true}
                />
              )}
            </div>
          </section>
        )}

        {/* Empty state */}
        {!latest &&
          status === "idle" && (
            <div className="empty-state">
              <div className="empty-state-icon">
                <Mic size={18} />
              </div>

              <div>
                <strong>
                  Your conversation will appear here
                </strong>

                <p>
                  Ask about your company,
                  resources, reports or
                  anything you have access to.
                </p>
              </div>
            </div>
          )}

        {/* Footer status */}
        <div className="system-status">
          <div className="system-item">
            <span className="system-dot" />
            Voice authentication
          </div>

          <div className="system-divider" />

          <div className="system-item">
            <ShieldCheck size={14} />
            RBAC enabled
          </div>

          <div className="system-divider" />

          <div className="system-item">
            <Activity size={14} />
            V3 pipeline
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="voice-footer">
        <span>
          VOICE RBAC AI V3
        </span>

        <span>
          Secure • Private • Voice-first
        </span>
      </footer>
    </main>
  );
}

function SecurityItem({
  label,
  value,
  success,
}: {
  label: string;
  value: string;
  success: boolean;
}) {
  return (
    <div className="security-item">
      <div
        className={`security-check ${
          success
            ? "security-success"
            : "security-failed"
        }`}
      >
        {success ? (
          <Check size={13} />
        ) : (
          <X size={13} />
        )}
      </div>

      <div>
        <div className="security-label">
          {label}
        </div>

        <div className="security-value">
          {value}
        </div>
      </div>
    </div>
  );
}

function formatSimilarity(
  similarity: number
) {
  const percentage =
    similarity <= 1
      ? similarity * 100
      : similarity;

  return percentage.toFixed(1);
}