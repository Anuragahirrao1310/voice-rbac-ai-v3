import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

export async function POST(request: NextRequest) {
  const backendUrl = process.env.V3_BACKEND_URL;

  console.log("=================================");
  console.log("VOICE COMMAND PROXY");
  console.log("V3_BACKEND_URL:", backendUrl);
  console.log("=================================");

  if (!backendUrl) {
    return NextResponse.json(
      {
        detail: "V3_BACKEND_URL is not configured.",
      },
      { status: 500 }
    );
  }

  const incomingForm = await request.formData();

  const audio = incomingForm.get("audio");

  if (!(audio instanceof File)) {
    return NextResponse.json(
      {
        detail: "Audio file is required.",
      },
      { status: 400 }
    );
  }

  console.log("Audio received:");
  console.log("name:", audio.name);
  console.log("type:", audio.type);
  console.log("size:", audio.size);

  const formData = new FormData();

  formData.append(
    "audio",
    audio,
    audio.name || "voice-command.wav"
  );

  const targetUrl = `${backendUrl.replace(/\/$/, "")}/api/voice/command`;

  console.log("Sending request to:");
  console.log(targetUrl);

  try {
    const response = await fetch(targetUrl, {
      method: "POST",
      body: formData,
      cache: "no-store",
    });

    console.log("Backend response status:", response.status);
    console.log(
      "Backend content-type:",
      response.headers.get("content-type")
    );

    const contentType =
      response.headers.get("content-type") || "";

    if (!contentType.includes("audio/")) {
      const body = await response.text();

      console.log("Backend response body:");
      console.log(body);

      return new NextResponse(body, {
        status: response.status,
        headers: {
          "Content-Type":
            contentType || "application/json",
          "Cache-Control": "no-store",
        },
      });
    }

    const audioData = await response.arrayBuffer();

    const headers = new Headers();

    headers.set("Content-Type", contentType);
    headers.set("Cache-Control", "no-store");

    const metadata =
      response.headers.get("X-Voice-Result-B64");

    if (metadata) {
      headers.set("X-Voice-Result-B64", metadata);
    }

    return new NextResponse(audioData, {
      status: response.status,
      headers,
    });
  } catch (error) {
    console.error("=================================");
    console.error("BACKEND FETCH FAILED");
    console.error("=================================");
    console.error(error);

    return NextResponse.json(
      {
        detail: "Unable to connect to the V3 backend.",
        error:
          error instanceof Error
            ? error.message
            : String(error),
      },
      { status: 502 }
    );
  }
}