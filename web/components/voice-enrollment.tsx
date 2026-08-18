"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { encodeWav } from "@/lib/voice/wav-encoder";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ||
  "http://127.0.0.1:8000";

const TOTAL_SAMPLES = 5;
const RECORDING_SECONDS = 10;

type Stage =
  | "idle"
  | "starting"
  | "recording"
  | "converting"
  | "uploading"
  | "complete"
  | "error";

export function VoiceEnrollment() {
  const [stage, setStage] = useState<Stage>("idle");
  const [sampleNumber, setSampleNumber] = useState(1);
  const [seconds, setSeconds] = useState(0);
  const [uploadedSamples, setUploadedSamples] = useState<number[]>([]);
  const [enrollmentId, setEnrollmentId] =
    useState<string | null>(null);
  const [profileId, setProfileId] =
    useState<string | null>(null);
  const [error, setError] = useState("");

  const mediaRecorderRef =
    useRef<MediaRecorder | null>(null);

  const streamRef =
    useRef<MediaStream | null>(null);

  const chunksRef =
    useRef<Blob[]>([]);

  const timerRef =
    useRef<ReturnType<typeof setInterval> | null>(null);

  const clearTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  const stopTracks = () => {
    streamRef.current?.getTracks().forEach((track) => {
      track.stop();
    });

    streamRef.current = null;
  };

  useEffect(() => {
    return () => {
      clearTimer();
      stopTracks();
    };
  }, []);

  /* ---------------------------------------------
     START ENROLLMENT
  --------------------------------------------- */

  const startEnrollment = async () => {
    try {
      setStage("starting");
      setError("");

      const response = await fetch(
        `${BACKEND_URL}/api/enrollment/start`,
        {
          method: "POST",
        }
      );

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(
          data.detail ||
            "Could not start enrollment."
        );
      }

      setEnrollmentId(data.enrollment_id);
      setUploadedSamples([]);
      setSampleNumber(1);
      setSeconds(0);
      setStage("idle");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not start enrollment."
      );

      setStage("error");
    }
  };

  /* ---------------------------------------------
     CONVERT AUDIO → 16 KHZ MONO WAV
  --------------------------------------------- */

  const convertToWav = async (
    audioBlob: Blob
  ): Promise<Blob> => {
    const arrayBuffer =
      await audioBlob.arrayBuffer();

    const audioContext =
      new AudioContext();

    try {
      const decoded =
        await audioContext.decodeAudioData(
          arrayBuffer
        );

      const source =
        decoded.getChannelData(0);

      const targetSampleRate = 16000;

      const targetLength =
        Math.round(
          decoded.duration *
            targetSampleRate
        );

      const offlineContext =
        new OfflineAudioContext(
          1,
          targetLength,
          targetSampleRate
        );

      const buffer =
        offlineContext.createBuffer(
          1,
          source.length,
          decoded.sampleRate
        );

      buffer.copyToChannel(
        source,
        0
      );

      const sourceNode =
        offlineContext.createBufferSource();

      sourceNode.buffer = buffer;

      sourceNode.connect(
        offlineContext.destination
      );

      sourceNode.start(0);

      const rendered =
        await offlineContext.startRendering();

      const samples =
        rendered.getChannelData(0);

      const wav = encodeWav(
        samples,
        targetSampleRate
      );

      return wav.blob;
    } finally {
      await audioContext.close();
    }
  };

  /* ---------------------------------------------
     UPLOAD SAMPLE
  --------------------------------------------- */

  const uploadSample = async (
    wavBlob: Blob
  ) => {
    if (!enrollmentId) {
      throw new Error(
        "Enrollment session not found."
      );
    }

    setStage("uploading");

    const formData = new FormData();

    formData.append(
      "sample",
      wavBlob,
      `sample_${sampleNumber}.wav`
    );

    const response = await fetch(
      `${BACKEND_URL}/api/enrollment/${enrollmentId}/sample/${sampleNumber}`,
      {
        method: "POST",
        body: formData,
      }
    );

    const data =
      await response.json();

    if (!response.ok || !data.success) {
      throw new Error(
        data.detail ||
          "Sample upload failed."
      );
    }

    setUploadedSamples(
      data.uploaded_samples || []
    );

    if (
      sampleNumber <
      TOTAL_SAMPLES
    ) {
      setSampleNumber(
        (current) => current + 1
      );

      setSeconds(0);
      setStage("idle");
    } else {
      await completeEnrollment();
    }
  };

  /* ---------------------------------------------
     COMPLETE ENROLLMENT
  --------------------------------------------- */

  const completeEnrollment =
    async () => {
      if (!enrollmentId) {
        throw new Error(
          "Enrollment session not found."
        );
      }

      setStage("uploading");

      const response =
        await fetch(
          `${BACKEND_URL}/api/enrollment/${enrollmentId}/complete`,
          {
            method: "POST",
          }
        );

      const data =
        await response.json();

      if (
        !response.ok ||
        !data.success
      ) {
        throw new Error(
          data.detail ||
            "Could not create voice profile."
        );
      }

      setProfileId(
        data.profile_id
      );

      setStage("complete");
    };

  /* ---------------------------------------------
     RECORD 10 SECONDS
  --------------------------------------------- */

  const startRecording = async () => {
    if (!enrollmentId) {
      setError(
        "Please start enrollment first."
      );

      setStage("error");

      return;
    }

    try {
      setError("");
      setSeconds(0);
      chunksRef.current = [];

      const stream =
        await navigator.mediaDevices.getUserMedia(
          {
            audio: {
              channelCount: 1,
              echoCancellation: true,
              noiseSuppression: true,
              autoGainControl: true,
            },
          }
        );

      streamRef.current =
        stream;

      let mimeType = "";

      if (
        MediaRecorder.isTypeSupported(
          "audio/webm;codecs=opus"
        )
      ) {
        mimeType =
          "audio/webm;codecs=opus";
      } else if (
        MediaRecorder.isTypeSupported(
          "audio/webm"
        )
      ) {
        mimeType =
          "audio/webm";
      } else {
        throw new Error(
          "This browser does not support audio recording."
        );
      }

      const recorder =
        new MediaRecorder(
          stream,
          { mimeType }
        );

      mediaRecorderRef.current =
        recorder;

      recorder.ondataavailable =
        (event) => {
          if (
            event.data.size > 0
          ) {
            chunksRef.current.push(
              event.data
            );
          }
        };

      recorder.onstop =
        async () => {
          clearTimer();
          stopTracks();

          try {
            setStage(
              "converting"
            );

            const recordedBlob =
              new Blob(
                chunksRef.current,
                {
                  type: mimeType,
                }
              );

            const wavBlob =
              await convertToWav(
                recordedBlob
              );

            await uploadSample(
              wavBlob
            );
          } catch (err) {
            setError(
              err instanceof Error
                ? err.message
                : "Could not process the recording."
            );

            setStage("error");
          }
        };

      recorder.start();

      setStage("recording");

      timerRef.current =
        setInterval(() => {
          setSeconds(
            (current) => {
              const next =
                current + 1;

              if (
                next >=
                RECORDING_SECONDS
              ) {
                clearTimer();

                if (
                  mediaRecorderRef.current &&
                  mediaRecorderRef
                    .current.state !==
                    "inactive"
                ) {
                  mediaRecorderRef.current.stop();
                }

                return RECORDING_SECONDS;
              }

              return next;
            }
          );
        }, 1000);
    } catch (err) {
      clearTimer();
      stopTracks();

      setError(
        err instanceof Error
          ? err.message
          : "Microphone permission is required."
      );

      setStage("error");
    }
  };

  const progress =
    (uploadedSamples.length /
      TOTAL_SAMPLES) *
    100;

  /* ---------------------------------------------
     COMPLETE SCREEN
  --------------------------------------------- */

  if (stage === "complete") {
    return (
      <main className="min-h-screen bg-[#020606] text-white">
        <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6">
          <Link
            href="/"
            className="flex items-center gap-3"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-full border border-cyan-300/20 bg-cyan-300/[0.06] text-xs font-semibold text-cyan-300">
              V3
            </span>

            <span className="text-sm font-medium tracking-wide text-white/80">
              VOICE
            </span>
          </Link>

          <Link
            href="/"
            className="rounded-full border border-white/10 bg-white/[0.03] px-4 py-2 text-xs text-white/50 transition hover:border-cyan-300/30 hover:bg-cyan-300/[0.05] hover:text-cyan-200"
          >
            ← Assistant
          </Link>
        </header>

        <section className="flex min-h-[calc(100vh-90px)] items-center justify-center px-6 pb-16">
          <div className="w-full max-w-lg text-center">
            <div className="relative mx-auto flex h-24 w-24 items-center justify-center">
              <div className="absolute inset-0 rounded-full bg-cyan-300/[0.06] blur-2xl" />

              <div className="relative flex h-20 w-20 items-center justify-center rounded-full border border-cyan-300/30 bg-cyan-300/[0.07] text-3xl text-cyan-300 shadow-[0_0_60px_rgba(34,211,238,0.12)]">
                ✓
              </div>
            </div>

            <p className="mt-9 text-[10px] uppercase tracking-[0.4em] text-cyan-300/60">
              Voice Profile
            </p>

            <h1 className="mt-3 text-4xl font-medium tracking-tight sm:text-5xl">
              Profile created.
            </h1>

            <p className="mt-4 text-sm leading-6 text-white/40">
              Your voice has been securely
              registered.
            </p>

            <div className="mt-10 rounded-[28px] border border-white/10 bg-white/[0.025] p-8 shadow-2xl">
              <p className="text-[10px] uppercase tracking-[0.3em] text-white/25">
                Profile ID
              </p>

              <p className="mt-3 font-mono text-sm text-white/80">
                {profileId}
              </p>

              <div className="mx-auto mt-6 inline-flex items-center gap-2 rounded-full border border-yellow-300/20 bg-yellow-300/[0.06] px-4 py-2 text-xs text-yellow-200">
                <span>●</span>
                Pending approval
              </div>

              <p className="mx-auto mt-5 max-w-sm text-xs leading-5 text-white/35">
                Management approval is required
                before this voice profile can
                access the assistant.
              </p>
            </div>

            <Link
              href="/"
              className="mt-8 inline-flex rounded-full bg-white px-7 py-3 text-sm font-medium text-black transition hover:bg-cyan-100"
            >
              Return to Assistant
            </Link>
          </div>
        </section>
      </main>
    );
  }

  /* ---------------------------------------------
     MAIN ENROLLMENT UI
  --------------------------------------------- */

  return (
    <main className="min-h-screen overflow-hidden bg-[#020606] text-white">
      {/* Background glow */}
      <div className="pointer-events-none fixed inset-0">
        <div className="absolute left-1/2 top-[-180px] h-[500px] w-[700px] -translate-x-1/2 rounded-full bg-cyan-400/[0.035] blur-[120px]" />

        <div className="absolute bottom-[-200px] right-[-150px] h-[400px] w-[400px] rounded-full bg-cyan-300/[0.025] blur-[100px]" />
      </div>

      {/* Header */}
      <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-6">
        <Link
          href="/"
          className="group flex items-center gap-3"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-full border border-cyan-300/20 bg-cyan-300/[0.05] text-xs font-semibold text-cyan-300 transition group-hover:border-cyan-300/40">
            V3
          </span>

          <div>
            <p className="text-sm font-medium tracking-wide text-white/80">
              VOICE
            </p>

            <p className="text-[9px] uppercase tracking-[0.25em] text-white/25">
              Secure AI
            </p>
          </div>
        </Link>

        <Link
          href="/"
          className="rounded-full border border-white/10 bg-white/[0.025] px-4 py-2 text-xs text-white/50 backdrop-blur-md transition hover:border-cyan-300/30 hover:bg-cyan-300/[0.05] hover:text-cyan-200"
        >
          ← Back to Assistant
        </Link>
      </header>

      {/* Hero */}
      <section className="relative z-10 mx-auto flex w-full max-w-5xl flex-col items-center px-6 pb-20 pt-16">
        <div className="text-center">
          <p className="text-[10px] font-medium uppercase tracking-[0.4em] text-cyan-300/60">
            Secure Voice Access
          </p>

          <h1 className="mt-5 text-4xl font-medium tracking-tight sm:text-5xl lg:text-6xl">
            Create your
            <span className="block bg-gradient-to-r from-white via-white to-cyan-300 bg-clip-text text-transparent">
              voice profile.
            </span>
          </h1>

          <p className="mx-auto mt-5 max-w-xl text-sm leading-6 text-white/35">
            Your voice becomes your identity.
            Record five short natural samples
            to create your secure voice profile.
          </p>
        </div>

        {/* Main card */}
        <div className="relative mt-14 w-full max-w-2xl overflow-hidden rounded-[32px] border border-white/10 bg-white/[0.025] p-7 shadow-2xl backdrop-blur-xl sm:p-9">
          {/* Card glow */}
          <div className="pointer-events-none absolute left-1/2 top-0 h-72 w-72 -translate-x-1/2 rounded-full bg-cyan-300/[0.035] blur-[90px]" />

          <div className="relative">
            {/* Card header */}
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[9px] uppercase tracking-[0.3em] text-white/25">
                  Voice Enrollment
                </p>

                <h2 className="mt-2 text-base font-medium text-white/85">
                  Sample {sampleNumber} of{" "}
                  {TOTAL_SAMPLES}
                </h2>
              </div>

              <div className="rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[10px] text-white/35">
                {uploadedSamples.length}/
                {TOTAL_SAMPLES}
              </div>
            </div>

            {/* Progress */}
            <div className="mt-5 h-[2px] overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-cyan-300 transition-all duration-700"
                style={{
                  width: `${progress}%`,
                }}
              />
            </div>

            {/* Sample indicators */}
            <div className="mt-8 flex items-center justify-center gap-2">
              {Array.from({
                length: TOTAL_SAMPLES,
              }).map((_, index) => {
                const number =
                  index + 1;

                const complete =
                  uploadedSamples.includes(
                    number
                  );

                const active =
                  number === sampleNumber;

                return (
                  <div
                    key={number}
                    className={`h-1.5 rounded-full transition-all duration-500 ${
                      complete
                        ? "w-9 bg-cyan-300 shadow-[0_0_12px_rgba(103,232,249,0.35)]"
                        : active
                          ? "w-9 bg-white/50"
                          : "w-6 bg-white/10"
                    }`}
                  />
                );
              })}
            </div>

            {/* Content */}
            <div className="py-14 text-center">
              {/* INITIAL */}
              {stage === "idle" &&
                !enrollmentId && (
                  <>
                    <div className="relative mx-auto flex h-32 w-32 items-center justify-center">
                      <div className="absolute inset-0 rounded-full bg-cyan-300/[0.04] blur-2xl" />

                      <div className="relative flex h-28 w-28 items-center justify-center rounded-full border border-cyan-300/15 bg-cyan-300/[0.035] text-5xl shadow-[0_0_50px_rgba(34,211,238,0.07)]">
                        🎙️
                      </div>
                    </div>

                    <h3 className="mt-8 text-xl font-medium">
                      Ready when you are
                    </h3>

                    <p className="mx-auto mt-3 max-w-md text-xs leading-6 text-white/35">
                      Five short recordings.
                      Ten seconds each.
                      No manual stopping required.
                    </p>

                    <button
                      onClick={
                        startEnrollment
                      }
                      className="mt-8 rounded-full bg-white px-8 py-3.5 text-sm font-medium text-black shadow-lg transition duration-300 hover:scale-[1.02] hover:bg-cyan-100 active:scale-[0.98]"
                    >
                      Start enrollment
                    </button>
                  </>
                )}

              {/* STARTING */}
              {stage === "starting" && (
                <div className="py-6">
                  <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full border border-cyan-300/15 bg-cyan-300/[0.04]">
                    <div className="h-7 w-7 animate-spin rounded-full border-2 border-white/10 border-t-cyan-300" />
                  </div>

                  <h3 className="mt-7 text-lg font-medium">
                    Preparing enrollment
                  </h3>

                  <p className="mt-2 text-xs text-white/35">
                    Creating your secure session...
                  </p>
                </div>
              )}

              {/* READY FOR SAMPLE */}
              {stage === "idle" &&
                enrollmentId && (
                  <>
                    <div className="relative mx-auto flex h-32 w-32 items-center justify-center">
                      <div className="absolute inset-0 rounded-full bg-cyan-300/[0.045] blur-2xl" />

                      <div className="absolute inset-2 rounded-full border border-cyan-300/10" />

                      <div className="relative flex h-24 w-24 items-center justify-center rounded-full border border-cyan-300/20 bg-cyan-300/[0.045] text-4xl text-cyan-200 shadow-[0_0_50px_rgba(34,211,238,0.08)]">
                        🎙️
                      </div>
                    </div>

                    <h3 className="mt-8 text-xl font-medium">
                      Sample {sampleNumber}
                    </h3>

                    <p className="mt-3 text-xs leading-6 text-white/35">
                      Speak naturally and clearly
                      for ten seconds.
                    </p>

                    <button
                      onClick={
                        startRecording
                      }
                      className="mt-8 rounded-full bg-white px-8 py-3.5 text-sm font-medium text-black shadow-lg transition duration-300 hover:scale-[1.02] hover:bg-cyan-100 active:scale-[0.98]"
                    >
                      Start recording
                    </button>

                    <p className="mt-4 text-[10px] text-white/20">
                      Recording stops automatically
                    </p>
                  </>
                )}

              {/* RECORDING */}
              {stage === "recording" && (
                <>
                  <div className="relative mx-auto flex h-36 w-36 items-center justify-center">
                    <div className="absolute inset-0 animate-ping rounded-full border border-cyan-300/10" />

                    <div className="absolute inset-3 rounded-full border border-cyan-300/15" />

                    <div className="relative flex h-24 w-24 items-center justify-center rounded-full bg-cyan-300 text-3xl text-black shadow-[0_0_60px_rgba(34,211,238,0.2)]">
                      🎙️
                    </div>
                  </div>

                  <p className="mt-8 font-mono text-5xl font-light tracking-tight text-white">
                    00:
                    {seconds
                      .toString()
                      .padStart(2, "0")}
                  </p>

                  <div className="mx-auto mt-5 h-1 max-w-xs overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full rounded-full bg-cyan-300 transition-all duration-1000"
                      style={{
                        width: `${
                          (seconds /
                            RECORDING_SECONDS) *
                          100
                        }%`,
                      }}
                    />
                  </div>

                  <p className="mt-5 text-xs text-cyan-200/50">
                    Listening... recording
                    stops at 10 seconds
                  </p>
                </>
              )}

              {/* CONVERTING */}
              {stage === "converting" && (
                <div className="py-6">
                  <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full border border-cyan-300/15 bg-cyan-300/[0.04]">
                    <div className="h-7 w-7 animate-spin rounded-full border-2 border-white/10 border-t-cyan-300" />
                  </div>

                  <h3 className="mt-7 text-lg font-medium">
                    Processing your voice
                  </h3>

                  <p className="mt-2 text-xs text-white/35">
                    Preparing secure 16 kHz audio...
                  </p>
                </div>
              )}

              {/* UPLOADING */}
              {stage === "uploading" && (
                <div className="py-6">
                  <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full border border-cyan-300/15 bg-cyan-300/[0.04]">
                    <div className="h-7 w-7 animate-spin rounded-full border-2 border-white/10 border-t-cyan-300" />
                  </div>

                  <h3 className="mt-7 text-lg font-medium">
                    Securing your sample
                  </h3>

                  <p className="mt-2 text-xs text-white/35">
                    Uploading encrypted voice data...
                  </p>
                </div>
              )}

              {/* ERROR */}
              {stage === "error" && (
                <>
                  <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full border border-red-300/20 bg-red-300/[0.06] text-2xl text-red-300">
                    !
                  </div>

                  <h3 className="mt-7 text-xl font-medium">
                    Something went wrong
                  </h3>

                  <p className="mx-auto mt-3 max-w-md text-xs leading-6 text-red-300/70">
                    {error}
                  </p>

                  <button
                    onClick={() => {
                      setError("");
                      setStage(
                        enrollmentId
                          ? "idle"
                          : "idle"
                      );
                    }}
                    className="mt-7 rounded-full border border-white/10 bg-white/[0.03] px-6 py-3 text-xs text-white/60 transition hover:border-white/20 hover:bg-white/[0.06] hover:text-white"
                  >
                    Try again
                  </button>
                </>
              )}
            </div>

            {/* Bottom info */}
            <div className="border-t border-white/5 pt-5 text-center">
              <p className="text-[10px] leading-5 text-white/20">
                Your voice profile will remain pending
                until approved by management.
              </p>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-8 flex flex-col items-center gap-2 text-center">
          <p className="text-[10px] uppercase tracking-[0.25em] text-white/15">
            Voice RBAC AI · V3
          </p>

          <p className="text-[10px] text-white/15">
            Secure voice identity for your AI assistant
          </p>
        </div>
      </section>
    </main>
  );
}   