import streamlit as st
import requests
import base64
import edge_tts
import asyncio
import textwrap
from io import BytesIO
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Multi-AI Super App", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - মাল্টি-এআই ভিডিও মেকার ও সুপার অ্যাসিস্ট্যান্ট")

GEMINI_BASE = "https://" + "generativelanguage." + "googleapis.com" + "/v1beta/"
WIKI_API = "https://" + "commons." + "wikimedia.org/w/api.php"
OPENVERSE_API = "https://" + "api." + "openverse.org/v1/images/"

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip() if "GEMINI_API_KEY" in st.secrets else ""
user_key = st.text_input("🔑 আপনার Google Gemini API Key দিন", value=saved_key, type="password").strip()

# ১. মাল্টি-মডেল AI টেক্সট ও স্ক্রিপ্ট ইঞ্জিন (একটি ব্যস্ত থাকলে পরেরটি চলবে)
def ask_multi_ai(prompt):
    if not user_key:
        raise Exception("উপরে আপনার Google API Key টি পেস্ট করুন!")
    
    models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    last_err = ""
    for m in models:
        url = f"{GEMINI_BASE}models/{m}:generateContent?key={user_key}"
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=45)
            if res.status_code == 200 and res.text.strip():
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                last_err = f"Google Error ({res.status_code}): {res.text[:150]}"
        except Exception as e:
            last_err = str(e)
    raise Exception(f"সবগুলো মডেল চেষ্টা করা হয়েছে, সাময়িক সমস্যা: {last_err}")

# ২. ৪-স্তরের মাল্টি-ভিজ্যুয়াল ইঞ্জিন (একটি কাজ না করলে পরেরটি ছবি আনবে)
def get_multi_visual(keyword_en, scene_text, scene_num, filename):
    headers_web = {"User-Agent": "LitonAIVideoMaker/2.0 (contact@example.com)"}

    # ইঞ্জিন ১: Google Gemini AI Image Generation
    try:
        url_img = f"{GEMINI_BASE}models/gemini-2.5-flash-image:generateContent?key={user_key}"
        payload = {
            "contents": [{"parts": [{"text": f"Cinematic widescreen high quality visual of: {keyword_en}"}]}]
        }
        res = requests.post(url_img, headers={"Content-Type": "application/json"}, json=payload, timeout=25)
        if res.status_code == 200:
            for p in res.json()["candidates"][0]["content"]["parts"]:
                if "inlineData" in p:
                    img_bytes = base64.b64decode(p["inlineData"]["data"])
                    Image.open(BytesIO(img_bytes)).convert("RGB").resize((854, 480)).save(filename)
                    return "AI Image Engine"
    except Exception:
        pass

    # ইঞ্জিন ২: Wikimedia Commons Real HD Photos
    try:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {keyword_en}",
            "gsrnamespace": 6,
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 854,
            "format": "json"
        }
        w_res = requests.get(WIKI_API, params=params, headers=headers_web, timeout=15)
        if w_res.status_code == 200:
            pages = w_res.json().get("query", {}).get("pages", {})
            for _, page_data in pages.items():
                thumb_url = page_data.get("imageinfo", [{}])[0].get("thumburl")
                if thumb_url and not thumb_url.lower().endswith(".svg"):
                    img_r = requests.get(thumb_url, headers=headers_web, timeout=15)
                    if img_r.status_code == 200:
                        Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(filename)
                        return "Wikimedia Visual"
    except Exception:
        pass

    # ইঞ্জিন ৩: Openverse Free Photo Library
    try:
        ov_res = requests.get(OPENVERSE_API, params={"q": keyword_en, "page_size": 3}, headers=headers_web, timeout=15)
        if ov_res.status_code == 200:
            results = ov_res.json().get("results", [])
            for item in results:
                img_url = item.get("url") or item.get("thumbnail")
                if img_url:
                    img_r = requests.get(img_url, headers=headers_web, timeout=15)
                    if img_r.status_code == 200:
                        Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(filename)
                        return "Openverse Visual"
    except Exception:
        pass

    # ইঞ্জিন ৪: স্মার্ট টেক্সট ব্যানার (খালি সবুজ রঙের বদলে পরিষ্কার টাইটেল কার্ড)
    colors = [(15, 23, 42), (30, 58, 138), (88, 28, 135)]
    img = Image.new("RGB", (854, 480), color=colors[scene_num % 3])
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 824, 450], outline=(255, 255, 255), width=3)
    wrapped = textwrap.fill(keyword_en.upper(), width=28)
    draw.text((280, 210), f"SCENE {scene_num + 1}\n\n{wrapped}", fill=(255, 255, 255))
    img.save(filename)
    return "Smart Title Card"

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

tab1, tab2, tab3 = st.tabs(["🎬 ১ প্রম্পটে AI ভিডিও", "🤖 সব কাজের AI Agent", "🎙️ Text to Voice"])

with tab1:
    st.subheader("শুধু প্রম্পট লিখুন—মাল্টি-এআই ইঞ্জিন ছবি, স্ক্রিপ্ট ও ভয়েস দিয়ে ভিডিও বানাবে")
    prompt_input = st.text_area("ভিডিওর বিষয় বা প্রম্পট লিখুন", placeholder="যেমন: সমুদ্রের তলদেশের রহস্যময় জীবন নিয়ে একটি ভিডিও বানাও", height=100)
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    
    if st.button("🚀 পুরো ভিডিও তৈরি করুন", key="btn_vid"):
        if not prompt_input:
            st.error("দয়া করে ভিডিওর প্রম্পট লিখুন!")
        else:
            try:
                with st.spinner("১/৩: মাল্টি-এআই স্ক্রিপ্ট ও ছবির কীওয়ার্ড তৈরি করছে..."):
                    lang_instruction = "pure, natural Bengali" if "bn-BD" in v_lang else "clear English"
                    sys_prompt = (
                        f"Create a 3-scene video script for: '{prompt_input}'. "
                        f"For each scene, write ONE spoken sentence in {lang_instruction} AND a simple 2-word English visual search keyword (like 'ocean coral', 'deep sea fish', 'submarine'). "
                        f"Format strictly as 3 lines:\n"
                        f"Spoken sentence 1 | English keyword 1\n"
                        f"Spoken sentence 2 | English keyword 2\n"
                        f"Spoken sentence 3 | English keyword 3\n"
                        f"No numbers or extra text."
                    )
                    raw_plan = ask_multi_ai(sys_prompt)
                    lines = [line.strip() for line in raw_plan.split("\n") if "|" in line][:3]
                    
                    if not lines:
                        raise Exception("স্ক্রিপ্ট তৈরি হতে পারেনি, আবার বাটনে চাপ দিন।")

                with st.spinner("২/৩: ৪টি ভিজ্যুয়াল ইঞ্জিন থেকে ছবি ও ভয়েস তৈরি হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []
                    
                    for i, line in enumerate(lines):
                        parts = line.split("|")
                        voice_text = parts[0].strip()
                        img_keyword = parts[1].strip() if len(parts) > 1 else "nature"
                        
                        img_path = f"ai_scene_{i}.jpg"
                        source_used = get_multi_visual(img_keyword, voice_text, i, img_path)
                        st.image(img_path, caption=f"সিন {i+1} ({source_used}): {voice_text}", width=400)

                        audio_path = f"ai_voice_{i}.mp3"
                        asyncio.run(generate_audio(voice_text, voice_code, audio_path))

                        a_clip = AudioFileClip(audio_path)
                        i_clip = ImageClip(img_path).set_duration(a_clip.duration).set_audio(a_clip)
                        clips.append(i_clip)

                with st.spinner("৩/৩: সম্পূর্ণ ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    output_filename = "liton_ai_multi_video.mp4"
                    final_video.write_videofile(output_filename, fps=15, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
                    
                    st.success("আপনার পূর্ণাঙ্গ AI ভিডিও তৈরি সম্পন্ন!")
                    st.video(output_filename)
                    with open(output_filename, "rb") as f:
                        st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(str(e))

with tab2:
    st.subheader("যেকোনো প্রশ্ন করুন বা লেখা তৈরি করুন")
    user_task = st.text_area("কাজের নির্দেশ দিন", height=110)
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                with st.spinner("মাল্টি-এআই বিস্তারিত উত্তর লিখছে..."):
                    full_prompt = f"You are Liton AI. Provide a detailed, well-structured answer in natural Bengali (or English if asked): {user_task}"
                    st.markdown(ask_multi_ai(full_prompt))
            except Exception as e:
                st.error(str(e))

with tab3:
    st.subheader("লেখা থেকে ভয়েস তৈরি (API Key ছাড়াই চলবে)")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন", height=110)
    tts_voice = st.selectbox("কণ্ঠ বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"], key="tts_v")
    if st.button("ভয়েস তৈরি করুন", key="btn_tts"):
        if not tts_text:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                with st.spinner("অডিও তৈরি হচ্ছে..."):
                    asyncio.run(generate_audio(tts_text, tts_voice.split(" ")[0], "speech.mp3"))
                    st.audio("speech.mp3")
                    with open("speech.mp3", "rb") as f:
                        st.download_button("অডিও ডাউনলোড করুন", f, file_name="liton_ai_voice.mp3")
            except Exception as e:
                st.error(f"অডিও তৈরিতে সমস্যা হয়েছে: {e}")
