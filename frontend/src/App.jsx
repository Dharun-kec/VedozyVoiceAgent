
import { useEffect, useRef, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";
const SESSION_KEY = "vedozy_active_chat";

const QUICK_REPLIES = [
  "How can Vedozy help my business?",
  "What services do you offer?",
  "I want to grow my business.",
];

export default function App({
  embedded = false,
  businessName = "vedozy",
  primaryColor = "#3157d5",
  welcomeMessage = "Tell us a little about yourself. Our AI assistant will help you explore how this business can support your goals.",
  position = "bottom-right",
}) {
  const firstMessage = `Hello, I would like to know how ${businessName} can help my business.`;
  const safePosition = position === "bottom-left" ? "bottom-left" : "bottom-right";
  const floatingPositionStyle =
    safePosition === "bottom-left"
      ? { left: "24px", right: "auto" }
      : { right: "24px", left: "auto" };
  const widgetThemeStyle = {
    "--vedozy-primary-color": primaryColor,
  };
  const [isOpen, setIsOpen] = useState(false);
  const [stage, setStage] = useState("welcome");

  const [phone, setPhone] = useState("");
  const [phoneConsent, setPhoneConsent] = useState(false);
  const [whatsappConsent, setWhatsappConsent] = useState(false);

  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);

  const [conversationId, setConversationId] = useState(null);
  const [conversationTitle, setConversationTitle] = useState("");
  const [previousConversations, setPreviousConversations] = useState([]);

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const messageListRef = useRef(null);
  const messageInputRef = useRef(null);

  // SESSION MANAGEMENT

  const saveSession = (customerPhone, activeConversationId) => {
    localStorage.setItem(
      SESSION_KEY,
      JSON.stringify({
        phone: customerPhone,
        conversationId: activeConversationId,
      })
    );
  };

  const clearSession = () => {
    localStorage.removeItem(SESSION_KEY);
    setConversationId(null);
    setConversationTitle("");
    setMessages([]);
  };

  // RESTORE SESSION

  useEffect(() => {
    const restoreSession = async () => {
      const savedSession = localStorage.getItem(SESSION_KEY);

      if (!savedSession) return;

      try {
        const session = JSON.parse(savedSession);

        if (!session.phone || !session.conversationId) {
          clearSession();
          return;
        }

        const response = await fetch(
          `${API_URL}/conversations/${encodeURIComponent(
            session.conversationId
          )}`
        );

        if (!response.ok) {
          throw new Error("Unable to restore previous conversation.");
        }

        const data = await response.json();

        setPhone(session.phone);
        setConversationId(data.conversation_id);
        setConversationTitle(data.title || "Previous conversation");

        setMessages(
          (data.messages || []).map((item, index) => ({
            id: `${data.conversation_id}-${index}`,
            sender: item.role === "user" ? "user" : "agent",
            text: item.content,
            time: null,
          }))
        );

        setStage("chat");
      } catch (restoreError) {
        console.error("Session restoration error:", restoreError);
        setError("Your previous chat could not be restored.");
        localStorage.removeItem(SESSION_KEY);
      }
    };

    restoreSession();
  }, []);

  // AUTO SCROLL

  useEffect(() => {
    if (messageListRef.current) {
      messageListRef.current.scrollTo({
        top: messageListRef.current.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [messages, isLoading, stage]);

  // FOCUS MESSAGE INPUT

  useEffect(() => {
    if (stage === "chat" && isOpen && !isLoading) {
      messageInputRef.current?.focus();
    }
  }, [stage, isOpen, isLoading]);

  // BACK TO MOBILE NUMBER ENTRY

  const goBackToPhoneEntry = () => {
    setError("");
    setStage("welcome");
  };

  // CHECK CUSTOMER

  const checkCustomer = async (event) => {
    event.preventDefault();

    if (!/^[6-9]\d{9}$/.test(phone)) {
      setError("Please enter a valid 10-digit Indian mobile number.");
      return;
    }

    setError("");
    setIsLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/customers/${encodeURIComponent(phone)}/conversations`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to check previous conversations."
        );
      }

      if (data.conversations && data.conversations.length > 0) {
        setPreviousConversations(data.conversations);
        setStage("existing");
      } else {
        await startNewConversation();
      }
    } catch (lookupError) {
      console.error("Customer lookup error:", lookupError);
      setError(
        lookupError.message || "Unable to connect to Vedozy. Please try again."
      );
    } finally {
      setIsLoading(false);
    }
  };

  // START NEW CONVERSATION

  const startNewConversation = async () => {
    if (!/^[6-9]\d{9}$/.test(phone)) {
      setError("Please enter a valid 10-digit Indian mobile number.");
      return;
    }

    setError("");
    setIsLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat/start`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          phone,
          message: firstMessage,
          phone_consent: phoneConsent,
          whatsapp_consent: whatsappConsent,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to start the conversation.");
      }

      setConversationId(data.conversation_id);
      setConversationTitle(data.title || "New conversation");

      setMessages([
        {
          id: `${data.conversation_id}-user`,
          sender: "user",
          text: data.user_message,
          time: new Date().toISOString(),
        },
        {
          id: `${data.conversation_id}-agent`,
          sender: "agent",
          text: data.agent_response,
          time: new Date().toISOString(),
        },
      ]);

      saveSession(phone, data.conversation_id);
      setStage("chat");
    } catch (startError) {
      console.error("Chat start error:", startError);
      setError(startError.message || "Unable to start the conversation.");
    } finally {
      setIsLoading(false);
    }
  };

  // CONTINUE EXISTING CONVERSATION

  const continueConversation = async (selectedConversationId) => {
    setError("");
    setIsLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/conversations/${encodeURIComponent(
          selectedConversationId
        )}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to retrieve this conversation."
        );
      }

      setConversationId(data.conversation_id);
      setConversationTitle(data.title || "Previous conversation");

      setMessages(
        (data.messages || []).map((item, index) => ({
          id: `${data.conversation_id}-${index}`,
          sender: item.role === "user" ? "user" : "agent",
          text: item.content,
          time: null,
        }))
      );

      saveSession(phone, data.conversation_id);
      setStage("chat");
    } catch (conversationError) {
      console.error("Conversation retrieval error:", conversationError);
      setError(
        conversationError.message || "Unable to retrieve the conversation."
      );
    } finally {
      setIsLoading(false);
    }
  };

  // SEND MESSAGE

  const sendChatMessage = async (text) => {
    const trimmedMessage = text.trim();

    if (!trimmedMessage || !conversationId || isLoading) return;

    setError("");
    setMessage("");
    setIsLoading(true);

    const userMessage = {
      id: `${Date.now()}-user`,
      sender: "user",
      text: trimmedMessage,
      time: new Date().toISOString(),
    };

    setMessages((previous) => [...previous, userMessage]);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: trimmedMessage,
          conversation_id: conversationId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to send your message.");
      }

      if (data.title) {
        setConversationTitle(data.title);
      }

      setMessages((previous) => [
        ...previous,
        {
          id: `${Date.now()}-agent`,
          sender: "agent",
          text: data.agent_response,
          time: new Date().toISOString(),
        },
      ]);
    } catch (messageError) {
      console.error("Message error:", messageError);

      setError(
        messageError.message ||
          "Message could not be delivered. Please try again."
      );
    } finally {
      setIsLoading(false);
    }
  };

  const sendMessage = (event) => {
    event.preventDefault();
    sendChatMessage(message);
  };

  const sendQuickReply = (quickReply) => {
    sendChatMessage(quickReply);
  };

  // PREVIOUS CONVERSATIONS

  const showPreviousConversations = async () => {
    if (!phone) return;

    setError("");
    setIsLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/customers/${encodeURIComponent(phone)}/conversations`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to retrieve conversations.");
      }

      setPreviousConversations(data.conversations || []);
      setStage("existing");
    } catch (historyError) {
      setError(historyError.message || "Unable to retrieve conversations.");
    } finally {
      setIsLoading(false);
    }
  };

  const startAnotherConversation = () => {
    clearSession();
    setError("");
    setMessage("");
    setStage("welcome");
  };

  // FORMAT MESSAGE TIME

  const formatMessageTime = (time) => {
    if (!time) return "";

    return new Date(time).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // FRONTEND

  return (
    <div
      className={`demo-page ${embedded ? "embedded-widget-page" : ""}`}
      style={widgetThemeStyle}
    >

      {/* DEMO WEBSITE — HIDDEN IN EMBEDDED MODE */}

      {!embedded && (
        <main className="demo-content">
          <span className="demo-label">VEDOZY CUSTOMER ENGAGEMENT</span>

          <h1>Business conversations, made smarter.</h1>

          <p>
            Discover how Vedozy can help your business grow through
            smarter customer engagement.
          </p>
        </main>
      )}

      {/* FLOATING LAUNCHER — ALWAYS VISIBLE */}

      <button
        type="button"
        className={`chat-launcher ${isOpen ? "is-open" : ""}`}
        onClick={() => {
          setIsOpen((previous) => !previous);
          setError("");
        }}
        aria-label={isOpen ? "Close Vedozy chat" : "Open Vedozy chat"}
        aria-expanded={isOpen}
        title={isOpen ? "Close chat" : "Open chat"}
        style={{ ...floatingPositionStyle, backgroundColor: primaryColor }}
      >
        {isOpen ? (
          <svg
            className="launcher-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            aria-hidden="true"
          >
            <path d="M18 6 6 18" />
            <path d="m6 6 12 12" />
          </svg>
        ) : (
          <svg
            className="launcher-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l-2 2v-5.5A7.5 7.5 0 1 1 20 11.5Z" />
            <path d="M8 11.5h8" />
            <path d="M8 8.5h5" />
          </svg>
        )}

        {!isOpen && <span className="launcher-pulse"></span>}
      </button>

      {/* CHAT WIDGET */}

      {isOpen && (
        <section
          className="chat-widget"
          aria-label={`${businessName} customer chat`}
          style={floatingPositionStyle}
        >

          {/* HEADER */}

          <header className="chat-header">

            {stage === "existing" && (
              <button
                type="button"
                className="header-back"
                onClick={goBackToPhoneEntry}
                aria-label="Back to mobile number entry"
                title="Back"
              >
                <svg
                  viewBox="0 0 24 24"
                  width="21"
                  height="21"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M19 12H5" />
                  <path d="m12 19-7-7 7-7" />
                </svg>
              </button>
            )}

            <div className="brand-mark" style={{ backgroundColor: primaryColor }}>v.</div>

            <div className="brand-details">
              <h2>{businessName}</h2>

              <span>
                <span className="online-dot"></span>
                AI Business Assistant
              </span>
            </div>

          </header>

          {/* WELCOME SCREEN */}

          {stage === "welcome" && (
            <div className="welcome-screen">

              <div className="welcome-hero">
                <span className="welcome-eyebrow">
                  YOUR BUSINESS, OUR PRIORITY
                </span>

                <div className="welcome-icon">✦</div>

                <h3>Let's grow your business.</h3>

                <p>{welcomeMessage}</p>
              </div>

              <div className="welcome-feature">
                <div className="feature-icon">✧</div>

                <div>
                  <strong>Smarter business conversations</strong>
                  <span>
                    Discover solutions tailored to your business needs.
                  </span>
                </div>
              </div>

              <form onSubmit={checkCustomer} className="prechat-form">

                <label htmlFor="phone">Your mobile number</label>

                <div className="phone-input">
                  <span>+91</span>

                  <input
                    id="phone"
                    type="tel"
                    inputMode="numeric"
                    autoComplete="tel-national"
                    placeholder="Enter 10-digit number"
                    value={phone}
                    onChange={(event) =>
                      setPhone(
                        event.target.value.replace(/\D/g, "").slice(0, 10)
                      )
                    }
                    required
                    maxLength={10}
                  />
                </div>

                <p className="privacy-note">
                  Your number helps us identify your previous conversations.
                  Sharing it does not automatically give permission for
                  promotional calls or WhatsApp messages.
                </p>

                <div className="consent-section">
                  <p className="consent-heading">
                    Contact preferences <span>Optional</span>
                  </p>

                  <label className="consent-option">
                    <input
                      type="checkbox"
                      checked={phoneConsent}
                      onChange={(event) =>
                        setPhoneConsent(event.target.checked)
                      }
                    />

                    <span>
                      I agree to receive phone calls from {businessName}.
                    </span>
                  </label>

                  <label className="consent-option">
                    <input
                      type="checkbox"
                      checked={whatsappConsent}
                      onChange={(event) =>
                        setWhatsappConsent(event.target.checked)
                      }
                    />

                    <span>
                      I agree to receive WhatsApp messages from {businessName}.
                    </span>
                  </label>
                </div>

                {error && (
                  <p className="chat-error" role="alert">
                    {error}
                  </p>
                )}

                <button
                  type="submit"
                  className="primary-button"
                  style={{ backgroundColor: primaryColor }}
                  disabled={isLoading}
                >
                  {isLoading ? "Please wait..." : "Continue to Vedozy"}
                  {!isLoading && <span>→</span>}
                </button>

                <p className="form-footer">
                  Your information is handled according to our applicable
                  privacy policy.
                </p>

              </form>
            </div>
          )}

          {/* EXISTING CONVERSATIONS */}

          {stage === "existing" && (
            <div className="welcome-screen">

              <div className="welcome-hero compact">
                <span className="welcome-eyebrow">
                  GOOD TO SEE YOU AGAIN
                </span>

                <div className="welcome-icon">↗</div>

                <h3>Welcome back!</h3>

                <p>
                  Choose a previous conversation or start a new one.
                </p>

                <span className="customer-number">
                  +91 {phone}
                </span>
              </div>

              <div className="prechat-form">

                <label>Previous conversations</label>

                <div className="previous-conversation-list">
                  {previousConversations.map((conversation) => (
                    <button
                      key={conversation.conversation_id}
                      type="button"
                      className="previous-conversation-item"
                      onClick={() =>
                        continueConversation(conversation.conversation_id)
                      }
                      disabled={isLoading}
                    >
                      <span className="conversation-icon">↗</span>

                      <span className="conversation-details">
                        <strong>
                          {conversation.title || "Previous conversation"}
                        </strong>

                        <small>
                          {conversation.created_at
                            ? new Date(
                                conversation.created_at
                              ).toLocaleString()
                            : "Previous conversation"}
                        </small>

                        <small>
                          Status: {conversation.status || "Available"}
                        </small>
                      </span>

                      <span className="conversation-arrow">→</span>
                    </button>
                  ))}
                </div>

                {error && (
                  <p className="chat-error" role="alert">
                    {error}
                  </p>
                )}

                <button
                  type="button"
                  className="primary-button"
                  style={{ backgroundColor: primaryColor }}
                  onClick={startNewConversation}
                  disabled={isLoading}
                >
                  {isLoading ? "Please wait..." : "Start a new conversation"}
                  {!isLoading && <span>+</span>}
                </button>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={startAnotherConversation}
                  disabled={isLoading}
                >
                  Use another mobile number
                </button>

              </div>
            </div>
          )}

          {/* ACTIVE CHAT */}

          {stage === "chat" && (
            <div className="chat-body">

              <div className="chat-status">
                <span>
                  <span className="online-dot"></span>
                  Connected to Vedozy AI
                </span>

                <button
                  type="button"
                  className="conversation-switch"
                  onClick={showPreviousConversations}
                  disabled={isLoading}
                >
                  Conversations
                </button>
              </div>

              <div className="active-conversation-title">
                {conversationTitle || "Current conversation"}
              </div>

              <div className="message-list" ref={messageListRef}>

                {messages.map((item, index) => {
                  const previousMessage = messages[index - 1];

                  const showAvatar =
                    item.sender === "agent" &&
                    (!previousMessage || previousMessage.sender !== "agent");

                  return (
                    <div
                      key={item.id}
                      className={`message-row ${item.sender}`}
                    >
                      {item.sender === "agent" && (
                        <div className="message-avatar">
                          {showAvatar ? "v." : ""}
                        </div>
                      )}

                      <div className="message-content">
                        <div className="message-bubble">
                          {item.text}
                        </div>

                        {item.time && (
                          <span className="message-time">
                            {formatMessageTime(item.time)}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}

                {isLoading && (
                  <div className="message-row agent">
                    <div className="message-avatar">v.</div>

                    <div className="message-bubble typing-bubble">
                      <span className="typing-dot"></span>
                      <span className="typing-dot"></span>
                      <span className="typing-dot"></span>
                    </div>
                  </div>
                )}

              </div>

              {messages.length <= 2 && !isLoading && (
                <div className="quick-replies">
                  <span>Suggested questions</span>

                  <div className="quick-reply-list">
                    {QUICK_REPLIES.map((reply) => (
                      <button
                        key={reply}
                        type="button"
                        className="quick-reply"
                        onClick={() => sendQuickReply(reply)}
                        disabled={isLoading}
                      >
                        {reply}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {error && (
                <p className="chat-error" role="alert">
                  {error}
                </p>
              )}

              <form className="message-form" onSubmit={sendMessage}>
                <input
                  ref={messageInputRef}
                  type="text"
                  placeholder="Message Vedozy..."
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  aria-label="Your message"
                  disabled={isLoading}
                />

                <button
                  type="submit"
                  disabled={!message.trim() || isLoading}
                  aria-label="Send message"
                  style={{ backgroundColor: primaryColor }}
                >
                  ↑
                </button>
              </form>

              <p className="chat-disclaimer">
                AI-generated responses may need verification.
              </p>

            </div>
          )}

          {/* FOOTER */}

          <footer className="chat-footer">
            <span>Powered by</span>
            <strong> {businessName}</strong>
          </footer>

        </section>
      )}
    </div>
  );
}
