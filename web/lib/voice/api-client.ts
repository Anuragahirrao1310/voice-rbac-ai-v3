export interface VoiceMetadata {
  success?: boolean;
  authenticated?: boolean;
  authorized?: boolean;

  employee_id?: string;
  name?: string;
  role?: string;

  resource?: string;
  question?: string;
  response?: string;

  similarity?: number;
}

export interface VoiceCommandResult {
  metadata: VoiceMetadata;
  audio: Blob | null;
}

function decodeMetadata(
  value: string
): VoiceMetadata {
  try {
    const binary = atob(value);

    const bytes = Uint8Array.from(
      binary,
      (char) => char.charCodeAt(0)
    );

    const json = new TextDecoder().decode(bytes);

    return JSON.parse(json);
  } catch {
    return {};
  }
}

export async function sendVoiceCommand(
  audio: Blob
): Promise<VoiceCommandResult> {
  const formData = new FormData();

  formData.append(
    "audio",
    audio,
    "voice-command.wav"
  );

  const response = await fetch(
    "/api/voice/command",
    {
      method: "POST",
      body: formData,
    }
  );

  if (!response.ok) {
    let message =
      "Voice command failed.";

    try {
      const errorData =
        await response.json();

      if (
        typeof errorData?.detail ===
        "string"
      ) {
        message = errorData.detail;
      }
    } catch {
      // Ignore JSON parsing errors.
    }

    throw new Error(message);
  }

  const metadataHeader =
    response.headers.get(
      "X-Voice-Result-B64"
    );

  const metadata =
    metadataHeader
      ? decodeMetadata(metadataHeader)
      : {};

  const contentType =
    response.headers.get(
      "content-type"
    ) || "";

  const audioBlob =
    contentType.includes("audio/")
      ? await response.blob()
      : null;

  return {
    metadata,
    audio: audioBlob,
  };
}
