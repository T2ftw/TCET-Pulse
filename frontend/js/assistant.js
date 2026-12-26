/**
 * TCET AI Assistant — Live database-backed conversational FAQ & query engine.
 */

document.addEventListener("DOMContentLoaded", () => {
  const esc = window.Pulse.escapeHtml;
  const chatMessages = document.getElementById("chatMessages");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("chatSendBtn");

  function appendBubble(role, text, meta = null) {
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role}`;

    const textDiv = document.createElement("div");
    textDiv.textContent = text;
    bubble.appendChild(textDiv);

    if (meta && role === "bot") {
      const metaDiv = document.createElement("div");
      metaDiv.className = "chat-meta";
      metaDiv.innerHTML = `
        <span class="badge badge-purple">${esc(meta.source || "TCET Pulse")}</span>
        <span style="color:var(--muted);">${meta.confidence || 90}% match</span>
        ${meta.action ? `<a href="${esc(meta.action.href)}" class="badge badge-blue" style="margin-left:auto;">${esc(meta.action.label)} ↗</a>` : ""}
      `;
      bubble.appendChild(metaDiv);
    }

    chatMessages.appendChild(bubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  async function askAssistant(question) {
    const clean = question.trim();
    if (!clean) return;
    appendBubble("user", clean);
    chatInput.value = "";
    sendBtn.disabled = true;

    const typing = document.createElement("div");
    typing.className = "chat-bubble bot";
    typing.textContent = "Querying live campus database...";
    chatMessages.appendChild(typing);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
      const res = await window.Pulse.api("/api/assistant", {
        method: "POST",
        body: { message: clean },
      });
      typing.remove();
      appendBubble("bot", res.reply, res);
    } catch (err) {
      typing.remove();
      appendBubble("bot", "Sorry, I couldn't reach the assistant API: " + err.message, {
        source: "Error",
        confidence: 0,
      });
    } finally {
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    askAssistant(chatInput.value);
  });

  document.querySelectorAll("[data-quick-prompt]").forEach((btn) => {
    btn.addEventListener("click", () => askAssistant(btn.dataset.quickPrompt));
  });

  document.getElementById("clearChatBtn")?.addEventListener("click", () => {
    chatMessages.innerHTML = "";
    appendBubble(
      "bot",
      "Chat cleared! Ask me about TCET departments, available laboratories, upcoming events, latest announcements, or live grievance statistics.",
      { source: "TCET Pulse Assistant", confidence: 100 }
    );
  });

  // Initial welcome message
  appendBubble(
    "bot",
    "Hello! I'm your TCET Pulse Campus Assistant — connected directly to the Python backend and live SQLite database.\n\nTry asking:\n• Where is the Computer Engineering department?\n• What events are happening soon?\n• Which laboratories are available?\n• How many complaints are pending?",
    { source: "Live DB Assistant", confidence: 100, action: { label: "View Dashboard", href: "/" } }
  );
});
