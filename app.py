import streamlit as st
import requests
import base64
import edge_tts
import asyncio
from io import BytesIO
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Pro Video & Agent", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - ১ প্রম্পটে পূর্ণাঙ্গ AI ভিডিও মেকার ও অ্যাসিস্ট্যান্ট")

GEMINI_BASE = "https://" + "generativelanguage." + "googleapis.com" + "/v1beta/"

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip() if "GEMINI_API_KEY" in st.secrets else ""
user_key = st.text_input("🔑 আপনার Google Gemini API Key দিন", value=saved_key, type="password").strip()

# ১. সুপার ফাস্ট টেক্সট ও স্ক্রিপ্ট জেনারেশন
def ask_gemini_fast(prompt):
    if not user_key:
        raise Exception("উপরে আপনার Google API Key টি পেস্ট করুন!")
    
    models = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    last_err = ""
    for m in models:
        url = f"{GEMINI_BASE}models/{m}:generateContent?key={user_key}"
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=60)
            if res.status_code == 200 and res.text.strip():
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                last_err = f"Google Error ({res.status_code}): {res.text[:200]}"
        except Exception as e:
            last_err = str(e)
    raise Exception(last_err)

# ২. আপনার একই Google API Key দিয়ে আসল AI ছবি তৈরি (ব্যাকআপ স্লাইডসহ)
def generate_scene_image(image_prompt, scene_num, filename):
    headers = {"Content-Type": "application/json"}
    
    # গুগলের Interactions API (Nano Banana 3) দিয়ে আসল AI ছবি তৈরির চেষ্টা
    try:
        url_inter = f"{GEMINI_BASE}interactions"
        headers_inter = {
            "Content-Type": "application/json",
            "x-goog-api-key": user_key
        }
        payload_inter = {
            "model": "gemini-nano-banana-3",
            "input": f"Cinematic, high-detail digital illustration, 16:9 widescreen: {image_prompt}"
        }
        res = requests.post(url_inter, headers=headers_inter, json=payload_inter, timeout=45)
        if res.status_code == 200:
            data = res.json()
            for step in data.get("steps", []):
                if step.get("type") == "model_output":
                    for block in step.get("content", []):
                        if block.get("type") == "image" and block.get("data"):
                            img_bytes = base64.b64decode(block["data"])
                            img = Image.open(BytesIO(img_bytes)).convert("RGB").resize((854, 480))
                            img.save(filename)
                            return True
    except Exception:
        pass

    # যদি ইমেজ মডেলের ফ্রি কোটা শেষ থাকে, তবে সুন্দর প্রফেশনাল ব্যাকআপ কার্ড তৈরি করবে (যাতে ভিডিও কখনোই আটকে না যায়)
    colors = [(15, 23, 42), (30, 58, 138), (17, 94, 89)]
    img = Image.new("RGB", (854, 480), color=colors[scene_num % 3])
    draw = ImageDraw.Draw(img)
    draw.rectangle([25, 25, 829, 455], outline=(255, 255, 255), width=3)
    draw.text((340, 225), f"LITON AI  |  SCENE {scene_num + 1}", fill=(255, 255, 255))
    img.save(filename)
    return False

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

tab1, tab2, tab3 = st.tabs(["🎬 ১ প্রম্পটে AI ভিডিও", "🤖 সব কাজের AI Agent", "🎙️ Text to Voice"])

# ট্যাব ১: ১ প্রম্পটে পূর্ণাঙ্গ AI ভিডিও (প্রথমে রাখা হয়েছে)
with tab1:
    st.subheader("শুধু আপনার আইডিয়া বা প্রম্পট লিখুন—পুরো ভিডিও অটোমেটিক তৈরি হবে")
    prompt_input = st.text_area("ভিডিওর প্রম্পট দিন", placeholder="যেমন: মহাকাশ ভ্রমণের ভবিষ্যৎ নিয়ে একটি অনুপ্রেরণামূলক ভিডিও বানাও", height=100)
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    
    if st.button("🚀 পুরো ভিডিও তৈরি করুন", key="btn_vid"):
        if not prompt_input:
            st.error("দয়া করে ভিডিওর প্রম্পট লিখুন!")
        else:
            try:
                with st.spinner("১/৩: এআই ভিডিওর স্ক্রিপ্ট ও ছবির দৃশ্য পরিকল্পনা করছে..."):
                    lang_instruction = "pure, natural Bengali" if "bn-BD" in v_lang else "clear English"
                    sys_prompt = (
                        f"Create a 3-scene video plan based on this prompt: '{prompt_input}'. "
                        f"For each of the 3 scenes, write ONE spoken voiceover sentence in {lang_instruction} AND ONE visual image prompt in English. "
                        f"Format strictly as 3 lines like this:\n"
                        f"Voiceover sentence 1 | English image description 1\n"
                        f"Voiceover sentence 2 | English image description 2\n"
                        f"Voiceover sentence 3 | English image description 3\n"
                        f"Do not add numbers, labels, or extra text."
                    )
                    raw_plan = ask_gemini_fast(sys_prompt)
                    lines = [line.strip() for line in raw_plan.split("\n") if "|" in line][:3]
                    
                    if not lines:
                        raise Exception("স্ক্রিপ্ট ফরম্যাট ঠিকমতো তৈরি হয়নি, অনুগ্রহ করে আবার বাটনে চাপ দিন।")

                with st.spinner("২/৩: প্রতিটি সিনের জন্য AI ছবি ও ভয়েস তৈরি হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []
                    
                    for i, line in enumerate(lines):
                        parts = line.split("|")
                        voice_text = parts[0].strip()
                        img_desc = parts[1].strip() if len(parts) > 1 else prompt_input
                        
                        st.write(f"**সিন {i+1}:** {voice_text}")
                        
                        img_path = f"ai_scene_{i}.jpg"
                        generate_scene_image(img_desc, i, img_path)

                        audio_path = f"ai_voice_{i}.mp3"
                        asyncio.run(generate_audio(voice_text, voice_code, audio_path))

                        a_clip = AudioFileClip(audio_path)
                        i_clip = ImageClip(img_path).set_duration(a_clip.duration).set_audio(a_clip)
                        clips.append(i_clip)

                with st.spinner("৩/৩: সম্পূর্ণ ভিডিও রেন্ডার হচ্ছে (মাত্র কয়েক সেকেন্ড লাগবে)..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    output_filename = "liton_ai_pro_video.mp4"
                    final_video.write_videofile(output_filename, fps=15, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
                    
                    st.success("আপনার পূর্ণাঙ্গ AI ভিডিও তৈরি হয়ে গেছে!")
                    st.video(output_filename)
                    with open(output_filename, "rb") as f:
                        st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(str(e))

# ট্যাব ২: সব কাজের AI Agent
with tab2:
    st.subheader("যেকোনো প্রশ্ন করুন বা লেখা তৈরি করুন")
    user_task = st.text_area("কাজের নির্দেশ দিন", height=110)
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                with st.spinner("Liton AI বিস্তারিত উত্তর লিখছে..."):
                    full_prompt = f"You are Liton AI. Provide a detailed, well-structured answer in natural Bengali (or English if asked): {user_task}"
                    st.markdown(ask_gemini_fast(full_prompt))
            except Exception as e:
                st.error(str(e))

# ট্যাব ৩: ফ্রি ভয়েস জেনারেটর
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
