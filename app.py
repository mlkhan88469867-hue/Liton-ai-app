import streamlit as st
from google import genai
import edge_tts
import asyncio
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
import textwrap

st.set_page_config(page_title="Liton AI", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - ফ্রি অল-ইন-ওয়ান AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

# সরাসরি স্ক্রিনেই API Key দেওয়ার সহজ বক্স (Secrets-এর ঝামেলা নেই)
api_key = st.text_input("🔑 আপনার Google Gemini API Key দিন (AIzaSy...)", type="password")

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# অফলাইন-প্রুফ স্লাইড ইমেজ তৈরি (কখনোই 402 বা 405 এরর দেবে না)
def create_slide_image(text, scene_num, filename):
    colors = [(20, 33, 61), (38, 70, 83), (42, 157, 143)]
    img = Image.new("RGB", (1280, 720), color=colors[scene_num % 3])
    draw = ImageDraw.Draw(img)
    wrapped_text = textwrap.fill(f"Scene {scene_num + 1}", width=30)
    draw.text((540, 320), wrapped_text, fill=(255, 255, 255))
    img.save(filename)

tab1, tab2, tab3 = st.tabs(["🤖 সব কাজের AI Agent", "🎬 Text to Video", "🎙️ Text to Voice"])

with tab1:
    st.subheader("যেকোনো প্রশ্ন করুন বা লেখা তৈরি করুন")
    user_task = st.text_area("আপনার নির্দেশ লিখুন (বাংলা বা ইংরেজি)")
    if st.button("উত্তর দিন", key="btn_agent"):
        if not api_key:
            st.error("উপরে আপনার Google Gemini API Key টি পেস্ট করুন!")
        elif not user_task:
            st.error("কিছু লিখুন!")
        else:
            try:
                with st.spinner("Liton AI লিখছে..."):
                    client = genai.Client(api_key=api_key.strip())
                    res = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"Reply in pure, natural, well-structured Bengali (or English if asked): {user_task}"
                    )
                    st.markdown(res.text)
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")

with tab2:
    st.subheader("টেক্সট থেকে ভয়েস ও স্লাইড ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও তৈরি করুন", key="btn_vid"):
        if not api_key or not topic:
            st.error("উপরে API Key এবং ভিডিওর বিষয় দিন!")
        else:
            try:
                with st.spinner("১/৩: স্ক্রিপ্ট লেখা হচ্ছে..."):
                    client = genai.Client(api_key=api_key.strip())
                    lang = "pure Bengali" if "bn-BD" in v_lang else "English"
                    prompt = f"Write a meaningful 3-sentence video script about '{topic}' in {lang}. Write ONLY 3 sentences, one per line, no numbers."
                    res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
                    sentences = [s.strip() for s in res.text.split("\n") if s.strip()][:3]
                    st.write("**স্ক্রিপ্ট:**", sentences)

                with st.spinner("২/৩: ভয়েস ও ভিডিও ক্লিপ তৈরি হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []
                    for i, sentence in enumerate(sentences):
                        img_path = f"slide_{i}.png"
                        create_slide_image(sentence, i, img_path)

                        audio_path = f"voice_{i}.mp3"
                        asyncio.run(generate_audio(sentence, voice_code, audio_path))

                        a_clip = AudioFileClip(audio_path)
                        i_clip = ImageClip(img_path).set_duration(a_clip.duration).set_audio(a_clip)
                        clips.append(i_clip)

                with st.spinner("৩/৩: ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    final_video.write_videofile("liton_video.mp4", fps=24, codec="libx264", audio_codec="aac")
                    st.success("ভিডিও তৈরি সম্পন্ন!")
                    st.video("liton_video.mp4")
                    with open("liton_video.mp4", "rb") as f:
                        st.download_button("ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")

with tab3:
    st.subheader("লেখা থেকে ভয়েস তৈরি (API Key ছাড়াই চলবে)")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন")
    tts_voice = st.selectbox("কণ্ঠ বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভয়েস তৈরি করুন", key="btn_tts"):
        if not tts_text:
            st.error("কিছু লিখুন!")
        else:
            try:
                with st.spinner("অডিও তৈরি হচ্ছে..."):
                    asyncio.run(generate_audio(tts_text, tts_voice.split(" ")[0], "speech.mp3"))
                    st.audio("speech.mp3")
                    with open("speech.mp3", "rb") as f:
                        st.download_button("অডিও ডাউনলোড করুন", f, file_name="liton_ai_voice.mp3")
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")
