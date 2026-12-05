import os, json, asyncio, requests, urllib.parse
import google.generativeai as genai
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials

TOPIC = "حیران کن حقائق"
VOICE = "ur-PK-AsadNeural"

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-1.5-flash")

def make_script():
    prompt = (
        f"موضوع: {TOPIC}. ایک وائرل یوٹیوب شارٹ کے لیے 5 چھوٹے جملے اردو میں لکھو۔ "
        "پہلا جملہ چونکانے والا سوال ہو۔ صرف JSON دو: "
        '{"title": "...", "lines": ["...", "..."], "prompts": ["english image prompt", "..."]}'
    )
    text = model.generate_content(prompt).text.strip().strip("`").replace("json", "", 1)
    return json.loads(text)

async def make_voice(lines):
    await edge_tts.Communicate(" ".join(lines), VOICE).save("voice.mp3")

def make_images(prompts):
    files = []
    for i, p in enumerate(prompts):
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p) + "?width=1080&height=1920"
        path = f"img{i}.jpg"
        open(path, "wb").write(requests.get(url, timeout=120).content)
        files.append(path)
    return files

def make_video(images):
    audio = AudioFileClip("voice.mp3")
    per = audio.duration / len(images)
    clips = [ImageClip(f).set_duration(per).resize(lambda t: 1 + 0.04 * t) for f in images]
    video = concatenate_videoclips(clips).set_audio(audio)
    video.write_videofile("out.mp4", fps=24)

def upload(title):
    creds = Credentials.from_authorized_user_info(json.loads(os.environ["YT_TOKEN"]))
    yt = build("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": title + " #Shorts", "description": "#Shorts", "categoryId": "27"},
            "status": {"privacyStatus": "public"}}
    yt.videos().insert(part="snippet,status", body=body,
                       media_body=MediaFileUpload("out.mp4")).execute()

if __name__ == "__main__":
    data = make_script()
    asyncio.run(make_voice(data["lines"]))
    make_video(make_images(data["prompts"]))
    if os.environ.get("TEST_MODE") != "1":
        upload(data["title"])
