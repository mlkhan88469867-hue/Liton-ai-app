import streamlit as st
import requests
import json
import edge_tts
import asyncio
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Super Fast", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - সুপার ফাস্ট AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

GEMINI_BASE = "https://" + "generativelanguage." + "googleapis.com" + "/v1beta/models/"

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip() if "GEMINI_API_KEY" in st.secrets else ""
user_key = st.text_input("🔑 আপনার Google Gemini API Key দিন", value=saved_key, type="password").strip()

# ১ সেকেন্ডে উত্তর শুরু করার জন্য স্ট্রিমিং ফাংশন
def def stream_gemini(prompt):
    if not user_key:
        raise Exception("উপরে আপনার Google API Key টি পেস্ট করুন!")
    
    # একটি মডেল ব্যস্ত (503) থাকলে অটোমেটিক পরের মডেলে চলে যাবে
    models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-helium"]
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"thinkingConfig": {"thinkingBudget": 0}}
    }
    
    last_err = ""
    for m in models:
        url = f"{GEMINI_BASE}{m}:streamGenerateContent?alt=sse&key={user_key}"
        res = requests.post(url, headers=headers, json=payload, stream=True, timeout=60)
        if res.status_code == 200:
            for line in res.iter_lines():
                if line:
                    decoded = line.decode("utf-8")
                    if decoded.startswith("data: "):
                        try:
                            chunk = json.loads(decoded[6:])
                            yield chunk["candidates"][0]["content"]["parts"][0]["text"]
                        except Exception:
                            continue
            return
        else:
            last_err = f"Google Error ({res.status_code}): {res.text[:200]}"
    raise Exception(last_err)


# ভিডিওর স্ক্রিপ্টের জন্য দ্রুতগতির ফাংশন
def ask_gemini_fast(prompt):
    full_text = ""
    for chunk in stream_gemini(prompt):
        full_text += chunk
    return full_text

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

def create_video_slide(scene_num, filename):
    colors = [(15, 23, 42), (30, 58, 138), (17, 94, 89), (88, 28, 135)]
    img = Image.new("RGB", (1280, 720), color=colors[scene_num % len(colors)])
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 40, 1240, 680], outline=(255, 255, 255), width=4)
    draw.text((550, 340), f"LITON AI  |  SCENE {scene_num + 1}", fill=(255, 255, 255))
    img.save(filename)

tab1, tab2, tab3 = st.tabs(["🤖 সব কাজের AI Agent", "🎬 Text to Video", "🎙️ Text to Voice (ফ্রি)"])

with tab1:
    st.subheader("যেকোনো প্রশ্ন করুন বা লেখা তৈরি করুন")
    user_task = st.text_area("কাজের নির্দেশ দিন", height=100)
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                full_prompt = f"Answer clearly and concisely in natural Bengali (or English if asked): {user_task}"
                st.write_stream(stream_gemini(full_prompt))
            except Exception as e:
                st.error(str(e))

with tab2:
    st.subheader("টেক্সট থেকে ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও তৈরি করুন", key="btn_vid"):
        if not topic:
            st.error("ভিডিওর বিষয় লিখুন!")
        else:
            try:
                with st.spinner("১/৩: স্ক্রিপ্ট লেখা হচ্ছে..."):
                    lang_instruction = "pure Bengali" if "bn-BD" in v_lang else "English"
                    script_prompt = f"Write a short 3-sentence video script about '{topic}' in {lang_instruction}. Write ONLY 3 sentences, one per line, no numbers."
                    raw_script = ask_gemini_fast(script_prompt)
                    sentences = [s.strip() for s in raw_script.split("\n") if s.strip()][:3]
                    st.info("**তৈরি হওয়া স্ক্রিপ্ট:**\n\n" + "\n\n".join(sentences))

                with st.spinner("২/৩: ভয়েস ও স্লাইড তৈরি হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []
                    for i, sentence in enumerate(sentences):
                        img_path = f"slide_{i}.png"
                        create_video_slide(i, img_path)

                        audio_path = f"voice_{i}.mp3"
                        asyncio.run(generate_audio(sentence, voice_code, audio_path))

                        a_clip = AudioFileClip(audio_path)
                        i_clip = ImageClip(img_path).set_duration(a_clip.duration).set_audio(a_clip)
                        clips.append(i_clip)

                with st.spinner("৩/৩: ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    output_filename = "liton_ai_video.mp4"
                    final_video.write_videofile(output_filename, fps=24, codec="libx264", audio_codec="aac")
                    st.success("ভিডিও তৈরি সম্পন্ন!")
                    st.video(output_filename)
                    with open(output_filename, "rb") as f:
                        st.download_button("ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(str(e))

with tab3:
    st.subheader("লেখা থেকে ভয়েস তৈরি (API Key ছাড়াই চলবে)")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন", height=100)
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
