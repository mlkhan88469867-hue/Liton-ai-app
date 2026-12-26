import streamlit as st
import requests
import edge_tts
import asyncio
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - All-in-One", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - পার্সোনাল AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

GEMINI_BASE = "https://" + "generativelanguage." + "googleapis.com" + "/v1beta/models/"

saved_key = st.secrets.get("GEMINI_API_KEY", "").strip() if "GEMINI_API_KEY" in st.secrets else ""
user_key = st.text_input("🔑 আপনার Google Gemini API Key দিন", value=saved_key, type="password").strip()

def ask_gemini(prompt):
    if not user_key:
        raise Exception("উপরে আপনার Google API Key টি পেস্ট করুন!")
    
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]

    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    last_err = ""
    for m in models:
        url = f"{GEMINI_BASE}{m}:generateContent?key={user_key}"
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=90)
            if res.status_code == 200 and res.text.strip():
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                last_err = f"Google Error ({res.status_code}): {res.text[:200]}"
        except Exception as e:
            last_err = str(e)
            
    raise Exception(last_err)

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# দ্রুত রেন্ডারিংয়ের জন্য হালকা ও পরিষ্কার স্লাইড (854x480)
def create_video_slide(scene_num, filename):
    colors = [(15, 23, 42), (30, 58, 138), (17, 94, 89), (88, 28, 135)]
    img = Image.new("RGB", (854, 480), color=colors[scene_num % len(colors)])
    draw = ImageDraw.Draw(img)
    draw.rectangle([25, 25, 829, 455], outline=(255, 255, 255), width=3)
    draw.text((340, 225), f"LITON AI  |  SCENE {scene_num + 1}", fill=(255, 255, 255))
    img.save(filename)

tab1, tab2, tab3 = st.tabs(["🤖 সব কাজের AI Agent", "🎬 Text to Video", "🎙️ Text to Voice (ফ্রি)"])

# ট্যাব ১: বিস্তারিত ও গোছানো উত্তর
with tab1:
    st.subheader("যেকোনো প্রশ্ন করুন বা লেখা তৈরি করুন")
    user_task = st.text_area("কাজের নির্দেশ দিন", height=110)
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                with st.spinner("Liton AI বিস্তারিত উত্তর লিখছে..."):
                    full_prompt = f"You are Liton AI. Provide a detailed, comprehensive, well-structured answer with clear headings and bullet points in natural Bengali (or English if the user asks in English). Do not give overly short answers. Request: {user_task}"
                    st.markdown(ask_gemini(full_prompt))
            except Exception as e:
                st.error(str(e))

# ট্যাব ২: সুপার ফাস্ট ভিডিও রেন্ডারিং (টাইম-আউট ছাড়া)
with tab2:
    st.subheader("টেক্সট থেকে ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও তৈরি করুন", key="btn_vid"):
        if not topic:
            st.error("ভিডিওর বিষয় লিখুন!")
        else:
            try:
                with st.spinner("১/৩: ভিডিওর স্ক্রিপ্ট লেখা হচ্ছে..."):
                    lang_instruction = "pure, natural Bengali" if "bn-BD" in v_lang else "English"
                    script_prompt = f"Write a clear 3-sentence video script about '{topic}' in {lang_instruction}. Write ONLY 3 sentences, one per line, without any numbers or symbols."
                    raw_script = ask_gemini(script_prompt)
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

                with st.spinner("৩/৩: দ্রুত ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    output_filename = "liton_ai_video.mp4"
                    # ultrafast প্রিসেট ও 15 fps দেওয়ায় মাত্র কয়েক সেকেন্ডেই রেন্ডার শেষ হবে
                    final_video.write_videofile(output_filename, fps=15, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
                    st.success("ভিডিও তৈরি সম্পন্ন!")
                    st.video(output_filename)
                    with open(output_filename, "rb") as f:
                        st.download_button("ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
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
