export interface WavAudio {
  blob: Blob;
  sampleRate: number;
  channels: number;
  duration: number;
}

export function encodeWav(
  samples: Float32Array,
  sampleRate = 16000
): WavAudio {
  const channels = 1;
  const bitsPerSample = 16;
  const bytesPerSample = bitsPerSample / 8;

  const dataSize = samples.length * bytesPerSample;

  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  let offset = 0;

  const writeString = (value: string) => {
    for (let i = 0; i < value.length; i++) {
      view.setUint8(offset++, value.charCodeAt(i));
    }
  };

  const writeUint32 = (value: number) => {
    view.setUint32(offset, value, true);
    offset += 4;
  };

  const writeUint16 = (value: number) => {
    view.setUint16(offset, value, true);
    offset += 2;
  };

  // RIFF
  writeString("RIFF");
  writeUint32(36 + dataSize);
  writeString("WAVE");

  // fmt
  writeString("fmt ");
  writeUint32(16);
  writeUint16(1);
  writeUint16(channels);
  writeUint32(sampleRate);

  const byteRate =
    sampleRate * channels * bytesPerSample;

  writeUint32(byteRate);
  writeUint16(channels * bytesPerSample);
  writeUint16(bitsPerSample);

  // data
  writeString("data");
  writeUint32(dataSize);

  // PCM
  for (let i = 0; i < samples.length; i++) {
    const sample = Math.max(
      -1,
      Math.min(1, samples[i])
    );

    const pcm =
      sample < 0
        ? sample * 0x8000
        : sample * 0x7fff;

    view.setInt16(offset, pcm, true);
    offset += 2;
  }

  const blob = new Blob([buffer], {
    type: "audio/wav",
  });

  return {
    blob,
    sampleRate,
    channels,
    duration: samples.length / sampleRate,
  };
}