#include <Arduino.h>
#include <ESP_I2S.h>
#include <LittleFS.h>

I2SClass I2S;

// =====================================================
// INMP441 PINS
// =====================================================

#define MIC_BCLK 9
#define MIC_WS   8
#define MIC_SD   7

// =====================================================
// AUDIO SETTINGS
// =====================================================

#define SAMPLE_RATE       16000
#define RECORD_SECONDS    10
#define NUM_TEST_RECORDINGS 5

#define AUDIO_SAMPLES \
    (SAMPLE_RATE * RECORD_SECONDS)

#define AUDIO_BYTES \
    (AUDIO_SAMPLES * sizeof(int16_t))

// =====================================================
// FILE
// =====================================================

const char *WAV_FILE = "/current.wav";

// =====================================================
// AUDIO BUFFER
// =====================================================

int16_t audioBuffer[512];

// =====================================================
// WAV HEADER
// =====================================================

struct WAVHeader
{
    char riff[4];

    uint32_t fileSize;

    char wave[4];

    char fmt[4];

    uint32_t fmtSize;

    uint16_t audioFormat;

    uint16_t numChannels;

    uint32_t sampleRate;

    uint32_t byteRate;

    uint16_t blockAlign;

    uint16_t bitsPerSample;

    char data[4];

    uint32_t dataSize;
};

// =====================================================
// START I2S
// =====================================================

bool startMicrophone()
{
    Serial.println("Starting I2S microphone...");

    I2S.setPins(
        MIC_BCLK,
        MIC_WS,
        -1,
        MIC_SD
    );

    bool started = I2S.begin(
        I2S_MODE_STD,
        SAMPLE_RATE,
        I2S_DATA_BIT_WIDTH_16BIT,
        I2S_SLOT_MODE_MONO
    );

    if (!started)
    {
        Serial.println("ERROR: I2S.begin() failed.");
        return false;
    }

    Serial.println("I2S microphone started.");

    return true;
}

// =====================================================
// WRITE WAV HEADER
// =====================================================

void writeWavHeader(File &file)
{
    WAVHeader header;

    memcpy(header.riff, "RIFF", 4);

    header.fileSize =
        36 + AUDIO_BYTES;

    memcpy(header.wave, "WAVE", 4);

    memcpy(header.fmt, "fmt ", 4);

    header.fmtSize = 16;

    header.audioFormat = 1;

    header.numChannels = 1;

    header.sampleRate = SAMPLE_RATE;

    header.byteRate =
        SAMPLE_RATE * 2;

    header.blockAlign = 2;

    header.bitsPerSample = 16;

    memcpy(header.data, "data", 4);

    header.dataSize = AUDIO_BYTES;

    file.write(
        (uint8_t *)&header,
        sizeof(WAVHeader)
    );
}

// =====================================================
// RECORD ONE WAV
// =====================================================

bool recordWav(int recordingNumber)
{
    Serial.println();
    Serial.println("================================");
    Serial.print("RECORDING TEST ");
    Serial.println(recordingNumber);
    Serial.println("================================");

    // -------------------------------------------------
    // Remove previous file
    // -------------------------------------------------

    if (LittleFS.exists(WAV_FILE))
    {
        LittleFS.remove(WAV_FILE);
    }

    // -------------------------------------------------
    // Open file
    // -------------------------------------------------

    File file =
        LittleFS.open(
            WAV_FILE,
            FILE_WRITE
        );

    if (!file)
    {
        Serial.println(
            "ERROR: Could not create WAV file."
        );

        return false;
    }

    // -------------------------------------------------
    // WAV header
    // -------------------------------------------------

    writeWavHeader(file);

    // -------------------------------------------------
    // Recording
    // -------------------------------------------------

    uint32_t totalSamples = 0;

    unsigned long startTime = millis();

    int lastSecond = -1;

    while (
        totalSamples < AUDIO_SAMPLES
    )
    {
        size_t bytesRead = 0;

        size_t requestedBytes =
            sizeof(audioBuffer);

        size_t samplesRead =
            I2S.readBytes(
                (char *)audioBuffer,
                requestedBytes
            );

        bytesRead = samplesRead;

        if (bytesRead == 0)
        {
            Serial.println(
                "WARNING: I2S returned 0 bytes."
            );

            delay(1);

            continue;
        }

        size_t samples =
            bytesRead / sizeof(int16_t);

        if (samples == 0)
        {
            continue;
        }

        uint32_t remaining =
            AUDIO_SAMPLES -
            totalSamples;

        if (
            samples > remaining
        )
        {
            samples = remaining;
        }

        size_t bytesToWrite =
            samples *
            sizeof(int16_t);

        size_t written =
            file.write(
                (uint8_t *)audioBuffer,
                bytesToWrite
            );

        if (
            written != bytesToWrite
        )
        {
            Serial.println(
                "ERROR: File write failed."
            );

            file.close();

            return false;
        }

        totalSamples += samples;

        // ---------------------------------------------
        // Progress
        // ---------------------------------------------

        int currentSecond =
            (millis() - startTime) / 1000;

        if (
            currentSecond != lastSecond &&
            currentSecond < RECORD_SECONDS
        )
        {
            Serial.print(
                "Recording "
            );

            Serial.print(
                recordingNumber
            );

            Serial.print(
                ": "
            );

            Serial.print(
                currentSecond
            );

            Serial.println(
                " seconds"
            );

            lastSecond =
                currentSecond;
        }
    }

    // -------------------------------------------------
    // Finish file
    // -------------------------------------------------

    file.flush();

    file.close();

    // -------------------------------------------------
    // Stop I2S
    // -------------------------------------------------

    I2S.end();

    // -------------------------------------------------
    // Verify WAV
    // -------------------------------------------------

    File verify =
        LittleFS.open(
            WAV_FILE,
            FILE_READ
        );

    if (!verify)
    {
        Serial.println(
            "ERROR: Could not reopen WAV."
        );

        return false;
    }

    size_t fileSize =
        verify.size();

    verify.close();

    // -------------------------------------------------
    // Result
    // -------------------------------------------------

    Serial.println();

    Serial.println(
        "Recording complete."
    );

    Serial.print(
        "Audio bytes: "
    );

    Serial.println(
        AUDIO_BYTES
    );

    Serial.print(
        "WAV file size: "
    );

    Serial.println(
        fileSize
    );

    Serial.print(
        "Free heap: "
    );

    Serial.println(
        ESP.getFreeHeap()
    );

    if (
        fileSize !=
        (AUDIO_BYTES + 44)
    )
    {
        Serial.println(
            "WARNING: Unexpected WAV size."
        );

        return false;
    }

    Serial.println(
        "WAV verification OK."
    );

    return true;
}

// =====================================================
// SETUP
// =====================================================

void setup()
{
    Serial.begin(115200);

    delay(2000);

    Serial.println();
    Serial.println(
        "================================"
    );
    Serial.println(
        "VOICE RBAC V3"
    );
    Serial.println(
        "ESP32-S3 AUDIO STAGE 1"
    );
    Serial.println(
        "================================"
    );

    // -------------------------------------------------
    // LittleFS
    // -------------------------------------------------

    if (!LittleFS.begin(true))
    {
        Serial.println(
            "ERROR: LittleFS initialization failed."
        );

        return;
    }

    Serial.print("LittleFS total bytes: ");
    Serial.println(LittleFS.totalBytes());

    Serial.print("LittleFS used bytes: ");
    Serial.println(LittleFS.usedBytes());

    Serial.print("LittleFS free bytes: ");
    Serial.println(
    LittleFS.totalBytes() -
    LittleFS.usedBytes()
);

    // -------------------------------------------------
    // Microphone
    // -------------------------------------------------

    if (!startMicrophone())
    {
        Serial.println(
            "ERROR: Microphone initialization failed."
        );

        return;
    }

    // -------------------------------------------------
    // Five independent recording tests
    // -------------------------------------------------

    Serial.println();

    Serial.println(
        "Starting 5 recording tests."
    );

    Serial.println(
        "NO Wi-Fi."
    );

    Serial.println(
        "NO BACKEND."
    );

    Serial.println(
        "NO UPLOAD."
    );

    Serial.println();

    for (
        int i = 1;
        i <= NUM_TEST_RECORDINGS;
        i++
    )
    {
        // Start I2S for every recording.
        if (!startMicrophone())
        {
            Serial.println(
                "ERROR: Could not restart microphone."
            );

            return;
        }

        delay(500);

        bool success =
            recordWav(i);

        if (!success)
        {
            Serial.print(
                "Recording test "
            );

            Serial.print(i);

            Serial.println(
                " FAILED."
            );

            return;
        }

        Serial.println();

        Serial.println(
            "Waiting 2 seconds before next recording..."
        );

        delay(2000);
    }

    Serial.println();
    Serial.println(
        "================================"
    );

    Serial.println(
        "ALL 5 RECORDING TESTS COMPLETED"
    );

    Serial.println(
        "================================"
    );

    Serial.println(
        "Stage 1 PASSED."
    );

    Serial.println(
        "Reset ESP32 to test again."
    );
}

// =====================================================
// LOOP
// =====================================================

void loop()
{
    delay(5000);
}