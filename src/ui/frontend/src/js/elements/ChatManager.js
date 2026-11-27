export default class ChatManager {
    API_URL = "/api/v1/chat/";

    #chatEl;
    #inputEl;
    #sendBtn;

    constructor() {
        this.#chatEl = document.getElementById("chat");
        this.#inputEl = document.getElementById("userInput");
        this.#sendBtn = document.getElementById("sendBtn");

        this.#sendBtn.addEventListener("click", () => {
            const text = this.#inputEl.value.trim();
            if (text) this.#sendMessage(text);
        });

        this.#inputEl.addEventListener("keydown", (e) => {
            if (e.key === "Enter") this.#sendBtn.click();
        });
    }

    #appendMessage(text, who) {
        const div = document.createElement("div");
        div.className = `msg ${who}`;
        div.textContent = text;
        this.#chatEl.appendChild(div);
        this.#chatEl.scrollTop = this.#chatEl.scrollHeight;
        return div;
    }

    #appendOptions(options, onPick) {
        const wrap = document.createElement("div");
        wrap.className = "options";
        options.forEach((opt) => {
            const btn = document.createElement("button");
            btn.textContent = opt;
            btn.onclick = () => onPick(opt);
            wrap.appendChild(btn);
        });
        this.#chatEl.appendChild(wrap);
        this.#chatEl.scrollTop = this.#chatEl.scrollHeight;
    }

    #appendRecommendations(response_content) {
        this.#appendMessage(response_content.summary, "assistant");

        response_content.recommendations.forEach((item) => {
            const card = document.createElement("div");
            card.className = "rec-card";
            card.innerHTML = `
            <h4>${item.title}</h4>
            <p>${item.description ?? ""}</p>
            <p class="explanation">${item.explanation}</p>
            `;
            this.#chatEl.appendChild(card);
        });
        this.#chatEl.scrollTop = this.#chatEl.scrollHeight;
    }

    async #sendMessage(text) {
        this.#appendMessage(text, "user");
        this.#inputEl.value = "";
        this.#sendBtn.disabled = true;

        try {
            const res = await fetch(this.API_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: text,
                }),
            });

            if (!res.ok) {
                this.#appendMessage(`Error: ${res.status} ${res.statusText}`, "assistant");
                return;
            }

            const data = await res.json();

            if (data.mode === "clarify") {
                const question = data.content.question;
                const options = data.content.options;
                this.#appendMessage(question, "assistant");
                if (options) {
                    this.#appendOptions(options, (choice) => this.#sendMessage(choice));
                }
            } else if (data.mode === "recommend") {
                this.#appendRecommendations(data.content);
            }
        } catch (err) {
            this.#appendMessage(`Network error: ${err.message}`, "assistant");
        } finally {
            this.#sendBtn.disabled = false;
        }
    }
}