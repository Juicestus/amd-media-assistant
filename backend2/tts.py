import os
import uuid
import asyncio
from azure.storage.blob.aio import BlobServiceClient
from azure.storage.blob import BlobClient
from dotenv import load_dotenv
import azure.cognitiveservices.speech as speechsdk

load_dotenv()

async def generate_tts(text: str, filename: str, on_complete=None):
    """
    Asynchronously generate TTS audio using Azure Speech SDK.
    Runs the blocking speech synthesis in a thread to avoid blocking the event loop.
    """
    speech_config = speechsdk.SpeechConfig(
        subscription=os.getenv('AZURE_TTS_KEY', "").strip(),
        region=os.getenv('AZURE_TTS_REGION', "").strip(),
    )
    speech_config.speech_synthesis_voice_name = "en-IN-ArjunNeural"
    audio_config = speechsdk.audio.AudioOutputConfig(filename=filename)
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=speech_config,
        audio_config=audio_config
    )

    print(f"Making TTS request on file ID {filename} for {len(text)} characters")

    # Run blocking SDK call in a background thread
    result = await asyncio.to_thread(synthesizer.speak_text_async(text).get)

    if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
        print(f"Synthesis for file ID {filename} finished")
        if on_complete:
            await on_complete()
    else:
        print(f"Error synthesizing audio for file ID {filename}: {result.cancellation_details.reason}")

    return result



async def get_blob_service_client() -> BlobServiceClient:
    connection_string = os.getenv("AZURE_BLOB_CONNECTION_STRING", "").strip()
    return BlobServiceClient.from_connection_string(connection_string)

async def upload_tts(filename: str):
    """Upload TTS WAV file to Azure Blob Storage asynchronously."""
    try:
        blob_service_client = await get_blob_service_client()
        container_client = blob_service_client.get_container_client("tts")

        async with container_client:
            blob_client = container_client.get_blob_client(filename)
            # Read file synchronously — it's fine for small audio files
            with open(filename, "rb") as data:
                await blob_client.upload_blob(data, overwrite=False)

        print(f"Uploaded block blob {filename} successfully")
    except Exception as e:
        print(f"Error uploading TTS file {filename}: {e}")


async def delete_tts(filename: str):
    try:
        blob_service_client = await get_blob_service_client()
        container_client = blob_service_client.get_container_client("tts")

        async with container_client:
            blob_client = container_client.get_blob_client(filename)
            await blob_client.delete_blob()

        print(f"Deleted block blob {filename}")
    except Exception as e:
        print(f"Error deleting TTS file {filename}: {e}")




async def remove_file(filename: str):
    try:
        await asyncio.to_thread(os.remove, filename)
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f"Error removing file {filename}: {e}")




async def main():
    filename = "test_tts.wav"
    text = "Hello, this is a test of the text to speech system."

    async def after_synthesis():
        await upload_tts(filename)
        await remove_file(filename)

    await generate_tts(text, filename, after_synthesis)


if __name__ == "__main__":
    asyncio.run(main())
