import streamlit as st
import requests
import edge_tts
import asyncio
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - All-in-One", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - পার্সোনাল AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

# গুগলের সম্পূর্ণ ও নির্ভুল অফিশিয়াল API ঠিকানা
GEMINI_BASE = "https://" + "generativelanguage." + "googleapis.com" + "/v1beta/models/"

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip() if "GEMINI_API_KEY" in st.secrets else ""
user_key = st.text_input("🔑 আপনার Google Gemini API Key দিন (AQ... অথবা AIzaSy...)", value=saved_key, type="password").strip()

def ask_gemini(prompt):
    if not user_key:
        raise Exception("উপরে আপনার Google API Key টি পেস্ট করুন!")
    
    # গুগলের বর্তমান সচল ও সর্বশেষ মডেলসমূহ
    models = ["gemini-3.8-flash"]
    last_error = ""
    
    for model_name in models:
        url = f"{GEMINI_BASE}{model_name}:generateContent?key={user_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {
        "thinkingConfig": {
            "thinkingBudget": 0
        }
    }
}

        try:
            res = requests.post(url, headers=headers, json=payload, timeout=65)
            if res.status_code == 200 and res.text.strip():
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                if res.text.strip():
                    try:
                        err_msg = res.json().get("error", {}).get("message", res.text)
                    except Exception:
                        err_msg = res.text[:200]
                else:
                    err_msg = "সার্ভার থেকে খালি রেসপন্স এসেছে"
                last_error = f"Google Error ({res.status_code}): {err_msg}"
        except Exception as e:
            last_error = str(e)
            
    raise Exception(last_error)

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
    st.subheader("আপনার যা প্রয়োজন তা লিখুন (বাংলা বা ইংরেজি)")
    user_task = st.text_area("কাজের নির্দেশ দিন (যেমন: ইমেইল লেখা, কোডিং, সাধারণ জ্ঞান বা যেকোনো প্রশ্ন)", height=120)
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে আপনার প্রশ্ন বা নির্দেশ লিখুন!")
        else:
            try:
                with st.spinner("Liton AI কাজ করছে..."):
                    full_prompt = f"You are Liton AI, a smart and polite assistant. Answer in clear, natural, well-structured Bengali (or English if the user asks in English). User request: {user_task}"
                    answer = ask_gemini(full_prompt)
                    st.markdown(answer)
            except Exception as e:
                st.error(str(e))

with tab2:
    st.subheader("টেক্সট থেকে অটোমেটিক স্ক্রিপ্ট ও ভয়েস ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও তৈরি করুন", key="btn_vid"):
        if not topic:
            st.error("ভিডিওর বিষয় লিখুন!")
        else:
            try:
                with st.spinner("১/৩: ভিডিওর স্ক্রিপ্ট লেখা হচ্ছে..."):
                    lang_instruction = "pure, natural Bengali" if "bn-BD" in v_lang else "clear English"
                    script_prompt = f"Write a meaningful, engaging 3-sentence video script about '{topic}' in {lang_instruction}. Write ONLY the 3 sentences, each on a new line, without any numbers, bullet points, or extra text."
                    raw_script = ask_gemini(script_prompt)
                    sentences = [s.strip() for s in raw_script.split("\n") if s.strip()][:3]
                    st.info("**তৈরি হওয়া স্ক্রিপ্ট:**\n\n" + "\n\n".join(sentences))

                with st.spinner("২/৩: ভয়েসওভার ও স্লাইড তৈরি হচ্ছে..."):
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

                with st.spinner("৩/৩: সম্পূর্ণ ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    output_filename = "liton_ai_video.mp4"
                    final_video.write_videofile(output_filename, fps=24, codec="libx264", audio_codec="aac")
                    
                    st.success("আপনার ভিডিও তৈরি সম্পন্ন হয়েছে!")
                    st.video(output_filename)
                    with open(output_filename, "rb") as f:
                        st.download_button("ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(str(e))

with tab3:
    st.subheader("যেকোনো লেখা থেকে মানুষের কণ্ঠে অডিও তৈরি (API Key ছাড়াই চলবে)")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন", height=120)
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
