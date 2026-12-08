import os
from typing import Any, Dict, Tuple

import gradio as gr
import requests

API_URL = os.getenv("ONCOHELPER_API_URL", "http://127.0.0.1:8000")


def _format_grounding(payload: Dict[str, Any]) -> str:
    grounding = payload.get("grounding", {})
    status = str(grounding.get("status", "unknown")).upper()
    score = float(grounding.get("grounding_score", 0.0))
    coverage = float(grounding.get("citation_coverage", 0.0))
    return (
        f"Evidence traceability: {status} | "
        f"score={score:.2f} | citation coverage={coverage:.0%}"
    )


def chat_with_agent(message: str, user_id: int) -> Tuple[str, str]:
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"message": message, "patient_id": int(user_id or 0)},
            timeout=90,
        )
        response.raise_for_status()
        payload = response.json()
        return payload.get("response", "No response from server"), _format_grounding(payload)
    except Exception as exc:
        return f"Error: {exc}", "Evidence traceability unavailable"


def create_memory(user_id, name, description):
    try:
        response = requests.post(
            f"{API_URL}/user-memories/",
            json={"user_id": int(user_id), "name": name or None, "description": description or None},
            timeout=20,
        )
        response.raise_for_status()
        return "Profile saved locally. Avoid entering sensitive clinical information in this demo."
    except Exception as exc:
        return f"Error saving profile: {exc}"


def get_memory(user_id):
    try:
        response = requests.get(f"{API_URL}/user-memories/user/{int(user_id)}", timeout=20)
        response.raise_for_status()
        memory = response.json()
        return (
            f"User ID: {memory.get('user_id')}\n"
            f"Name: {memory.get('name') or 'N/A'}\n"
            f"Description: {memory.get('description') or 'N/A'}\n"
            f"Last updated: {memory.get('updated_at') or 'N/A'}"
        )
    except Exception as exc:
        return f"Error retrieving profile: {exc}"


def create_chat_interface():
    with gr.Blocks(title="OncoHelper — Grounded Oncology Education") as demo:
        gr.Markdown(
            "# OncoHelper\n"
            "Retrieval-grounded oncology education with explicit source citations and an automated evidence-traceability audit.\n\n"
            "This prototype is educational and does not provide diagnosis or treatment advice."
        )

        with gr.Tab("Grounded Q&A"):
            chatbot = gr.Chatbot(type="messages", label="Conversation")
            patient_id = gr.Number(label="Optional local profile ID", value=0, precision=0)
            message = gr.Textbox(label="Question", placeholder="Ask a question covered by the knowledge base...")
            traceability = gr.Textbox(label="Evidence audit", interactive=False)
            with gr.Row():
                send_btn = gr.Button("Ask")
                clear_btn = gr.Button("Clear")

            def respond(user_message, history, user_id):
                if not user_message or not user_message.strip():
                    return "", history, ""
                history = history or []
                history.append({"role": "user", "content": user_message})
                bot_message, audit = chat_with_agent(user_message, user_id)
                history.append({"role": "assistant", "content": bot_message})
                return "", history, audit

            send_btn.click(
                respond,
                inputs=[message, chatbot, patient_id],
                outputs=[message, chatbot, traceability],
            )
            clear_btn.click(lambda: ([], ""), outputs=[chatbot, traceability], queue=False)

        with gr.Tab("Optional profile"):
            gr.Markdown(
                "Profiles are stored only in the local SQLite demo database. "
                "Do not enter sensitive personal or clinical information."
            )
            with gr.Row():
                profile_id = gr.Number(label="User ID", value=1, precision=0)
                profile_name = gr.Textbox(label="Display name")
                profile_description = gr.TextArea(label="Non-sensitive context")
            save_btn = gr.Button("Save profile")
            load_btn = gr.Button("Load profile")
            profile_output = gr.Textbox(label="Status / profile", lines=6, interactive=False)
            save_btn.click(
                create_memory,
                inputs=[profile_id, profile_name, profile_description],
                outputs=profile_output,
            )
            load_btn.click(get_memory, inputs=profile_id, outputs=profile_output)

        with gr.Tab("API status"):
            status_btn = gr.Button("Check API")
            status_output = gr.Textbox(interactive=False)

            def check_status():
                try:
                    response = requests.get(f"{API_URL}/health", timeout=10)
                    response.raise_for_status()
                    return f"API healthy: {response.json()}"
                except Exception as exc:
                    return f"API unavailable: {exc}"

            status_btn.click(check_status, outputs=status_output)
    return demo


if __name__ == "__main__":
    create_chat_interface().launch(server_name="0.0.0.0", server_port=7860, share=False)
