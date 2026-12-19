import streamlit as st
import ollama

st.set_page_config(
    page_title="My AI Chat",
    page_icon="🤖"
)

st.title("🤖 My ChatGPT")
st.write("Powered by Ollama + Streamlit")

# Store conversation history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
prompt = st.chat_input("Ask me anything...")

if prompt:

    # Display user question
    with st.chat_message("user"):
        st.markdown(prompt)

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    # Generate response
    with st.chat_message("assistant"):
        response = ollama.chat(
            model="llama3.2:3b",
            messages=st.session_state.messages
        )

        answer = response["message"]["content"]

        st.markdown(answer)

    # Save AI response
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })