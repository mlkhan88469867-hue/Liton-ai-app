import streamlit as st
import requests
import edge_tts
import asyncio
import textwrap
import re
from io import BytesIO
from PIL import Image, ImageDraw

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Prompt to Video", page_icon="🎬", layout="centered")
st.title("🎬 Liton AI - সিনেম্যাটিক ভিডিও মেকার")

WIKI_API = "https://" + "commons." + "wikimedia.org/w/api.php"
WP_EN_API = "https://" + "en." + "wikipedia.org/w/api.php"
WP_BN_API = "https://" + "bn." + "wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "LitonAIPromptVideo/1.0 (https://streamlit.io)"}

# বাংলা বা ইংরেজি প্রম্পট স্বয়ংক্রিয়ভাবে শনাক্ত করে স্ক্রিপ্ট ও ইংরেজি ভিজ্যুয়াল কীওয়ার্ড বের করা
def analyze_prompt_and_script(prompt):
    is_bengali = bool(re.search(r"[\u0980-\u09FF]", prompt))
    voice = "bn-BD-NabanitaNeural" if is_bengali else "en-US-AriaNeural"
    api_url = WP_BN_API if is_bengali else WP_EN_API
    english_keyword = prompt

    # বাংলা প্রম্পট হলে উইকিপিডিয়া ল্যাঙ্গুয়েজ লিংক থেকে অটোমেটিক ইংরেজি শব্দ বের করা (যাতে আসল ভিডিও পাওয়া যায়)
    try:
        r = requests.get(api_url, params={"action": "query", "list": "search", "srsearch": prompt, "format": "json", "srlimit": 1}, headers=HEADERS, timeout=15).json()
        search_res = r.get("query", {}).get("search", [])
        if search_res:
            title = search_res[0]["title"]
            if is_bengali:
                ll_r = requests.get(WP_BN_API, params={"action": "query", "prop": "langlinks", "lllang": "en", "titles": title, "format": "json"}, headers=HEADERS, timeout=15).json()
                for _, p in ll_r.get("query", {}).get("pages", {}).items():
                    if "langlinks" in p:
                        english_keyword = p["langlinks"][0]["*"]

            ext_r = requests.get(api_url, params={"action": "query", "prop": "extracts", "exintro": True, "explaintext": True, "titles": title, "format": "json"}, headers=HEADERS, timeout=15).json()
            for _, p in ext_r.get("query", {}).get("pages", {}).items():
                text = p.get("extract", "")
                if text:
                    delimiter = "।" if is_bengali else "."
                    sentences = [s.strip() + delimiter for s in text.split(delimiter) if len(s.strip()) > 15]
                    if len(sentences) >= 2:
                        return sentences[:3], english_keyword, voice
    except Exception:
        pass

    if is_bengali:
        fallback_script = [
            f"আজ আমরা জানব {prompt} সম্পর্কে কিছু গুরুত্বপূর্ণ ও অজানা তথ্য।",
            f"বর্তমান সময়ে {prompt} নিয়ে মানুষের কৌতূহল দিন দিন বেড়েই চলেছে।",
            f"সঠিক জ্ঞান ও ধারণার মাধ্যমে আমরা {prompt} বিষয়টি আরও ভালোভাবে বুঝতে পারি।"
        ]
    else:
        fallback_script = [
            f"Today we explore fascinating facts about {prompt}.",
            f"Around the world, {prompt} continues to inspire curiosity and discovery.",
            f"Understanding {prompt} opens up a whole new perspective on our world."
        ]
    return fallback_script, english_keyword, voice

# আসল চলমান ভিডিও ফুটেজ বা সিনেম্যাটিক মোশন ক্লিপ তৈরি
def get_cinematic_clip(search_keyword, duration, scene_num):
    try:
        params = {
            "action": "query", "generator": "search",
            "gsrsearch": f"filetype:video {search_keyword}",
            "gsrnamespace": 6, "gsrlimit": 5,
            "prop": "imageinfo", "iiprop": "url|size", "format": "json"
        }
        res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=20).json()
        for _, p_data in res.get("query", {}).get("pages", {}).items():
            info = p_data.get("imageinfo", [{}])[0]
            vid_url = info.get("url", "")
            if vid_url and info.get("size", 0) < 15_000_000 and (vid_url.endswith(".webm") or vid_url.endswith(".mp4")):
                v_r = requests.get(vid_url, headers=HEADERS, timeout=30)
                if v_r.status_code == 200:
                    raw_path = f"vid_{scene_num}.webm"
                    with open(raw_path, "wb") as f:
                        f.write(v_r.content)
                    clip = VideoFileClip(raw_path).without_audio()
                    clip = clip.loop(duration=duration) if clip.duration < duration else clip.subclip(0, duration)
                    return clip.resize((854, 480))
    except Exception:
        pass

    img_path = f"img_{scene_num}.jpg"
    got_img = False
    try:
        params_img = {
            "action": "query", "generator": "search",
            "gsrsearch": f"filetype:bitmap {search_keyword}",
            "gsrnamespace": 6, "gsrlimit": 5,
            "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 854, "format": "json"
        }
        res_i = requests.get(WIKI_API, params=params_img, headers=HEADERS, timeout=20).json()
        idx = 0
        for _, p_data in res_i.get("query", {}).get("pages", {}).items():
            t_url = p_data.get("imageinfo", [{}])[0].get("thumburl", "")
            if t_url and not t_url.lower().endswith(".svg"):
                if idx == scene_num or not got_img:
                    img_r = requests.get(t_url, headers=HEADERS, timeout=15)
                    if img_r.status_code == 200:
                        Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                        got_img = True
                        if idx == scene_num:
                            break
                idx += 1
    except Exception:
        pass

    if not got_img:
        colors = [(15, 23, 42), (30, 58, 138), (17, 94, 89)]
        img = Image.new("RGB", (854, 480), color=colors[scene_num % 3])
        draw = ImageDraw.Draw(img)
        draw.rectangle([25, 25, 829, 455], outline=(255, 255, 255), width=3)
        draw.text((280, 220), textwrap.fill(search_keyword.upper(), width=25), fill=(255, 255, 255))
        img.save(img_path)

    base_clip = ImageClip(img_path).set_duration(duration)
    return base_clip.resize(lambda t: 1 + 0.05 * t)

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# শুধু একটি প্রম্পট বক্স এবং একটি বাটন
prompt = st.text_area("আপনার ভিডিওর প্রম্পট লিখুন (বাংলা বা ইংরেজি)", placeholder="যেমন: বাঘ, মহাকাশ, তাজমহল, অথবা Ocean waves", height=110)

if st.button("🚀 ভিডিও তৈরি করুন", use_container_width=True):
    if not prompt.strip():
        st.error("দয়া করে প্রম্পট বক্সে কিছু লিখুন!")
    else:
        try:
            with st.spinner("ভিডিও তৈরি হচ্ছে, অনুগ্রহ করে কয়েক সেকেন্ড অপেক্ষা করুন..."):
                sentences, eng_kw, voice_code = analyze_prompt_and_script(prompt.strip())
                clips = []
                for i, sentence in enumerate(sentences):
                    audio_path = f"v_{i}.mp3"
                    asyncio.run(generate_audio(sentence, voice_code, audio_path))
                    a_clip = AudioFileClip(audio_path)

                    v_clip = get_cinematic_clip(eng_kw, a_clip.duration, i).set_audio(a_clip)
                    clips.append(v_clip)

                final_video = concatenate_videoclips(clips, method="compose")
                out_file = "liton_cinematic_video.mp4"
                final_video.write_videofile(out_file, fps=20, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)

            st.success("আপনার সিনেম্যাটিক ভিডিও তৈরি হয়ে গেছে!")
            st.video(out_file)
            with open(out_file, "rb") as f:
                st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_cinematic_video.mp4", use_container_width=True)
        except Exception as e:
            st.error(f"সমস্যা হয়েছে: {e}")
