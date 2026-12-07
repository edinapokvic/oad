export default class ChatManager {
    #API_URL = "/api/v1/chat/";
    #threadId = crypto.randomUUID();

    #chatEl;
    #inputEl;
    #sendBtn;

    #has_sent_message = false;

    constructor() {
        this.#chatEl = document.querySelector(".chat__messages");
        this.#inputEl = document.getElementById("userInput");
        this.#sendBtn = document.getElementById("sendBtn");

        this.#sendBtn.addEventListener("click", () => {
            const text = this.#inputEl.value.trim();
            if (text) {
                this.#sendMessage(text);
            }
        });
        
        this.#inputEl.addEventListener("input", this.#autoResize.bind(this));

        this.#inputEl.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendBtn.click();
            }
        });
    }

    #autoResize() {
        this.#inputEl.style.height = "auto";
        const maxHeight = 160;
        this.#inputEl.style.height = Math.min(this.#inputEl.scrollHeight, maxHeight) + "px";
        this.#inputEl.style.overflowY = this.#inputEl.scrollHeight > maxHeight ? "auto" : "hidden";
    }

    #appendMessage(text, who) {
        const div = document.createElement("div");
        div.className = `msg ${who}`;
        div.textContent = text;
        this.#chatEl.appendChild(div);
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
    }

    #appendRecommendations(response_content) {
        this.#appendMessage(response_content.summary, "assistant");

        response_content.recommendations.forEach((item) => {
            const card = document.createElement("div");
            card.className = "rec-card";
            const title = document.createElement("h4");
            title.textContent = item.title;
            const description = document.createElement("p");
            description.textContent = item.description ?? "";
            const explanation = document.createElement("p");
            explanation.className = "explanation";
            explanation.textContent = item.explanation;
            card.append(title, description, explanation);
            this.#chatEl.appendChild(card);
        });
    }

    async #sendMessage(text) {
        if (this.#sendBtn.disabled) {
            return;
        }

        if (!this.#has_sent_message) {
            document.body.classList.remove("no-message-sent");
            this.#inputEl.placeholder = "Response"
            this.#has_sent_message = true;
        }

        const user_message = this.#appendMessage(text, "user");
        this.#sendBtn.disabled = true;
        this.#inputEl.value = "";
        this.#autoResize();
        this.#toggleWaitingIndicator(true);

        try {
            const res = await fetch(`${this.#API_URL}${encodeURIComponent(this.#threadId)}`, {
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
            this.#toggleWaitingIndicator(false);
            this.#alignMessages(user_message);
            this.#focusInput();
        }
    }

    #alignMessages(user_message) {
        user_message.scrollIntoView({
            block: "start", 
            inline: "start"
        });
    }

    #focusInput() {
        this.#inputEl.focus();
    }

    #toggleWaitingIndicator(set_to) {
        document.body.classList.toggle("waiting-for-message", set_to);
    }
}
