import { useState } from "react";
import { parseTask, sendEmail } from "./api.js";
import "./App.css";

const TONE_OPTIONS = [
  { value: "formal", label: "Formal" },
  { value: "friendly", label: "Friendly" },
];

function extractRecipientHint(taskText) {
  const match = taskText.match(
    /\b(?:email|mail|remind|tell|ask|notify)\s+([A-Z][a-z]+)\b/i,
  );
  return match ? `${match[1].toLowerCase()}@example.com` : "";
}

export default function App() {
  const [taskInput, setTaskInput] = useState("");
  const [tone, setTone] = useState("formal");
  const [parsedTask, setParsedTask] = useState(null);
  const [emailDraft, setEmailDraft] = useState(null);
  const [requiresConfirmation, setRequiresConfirmation] = useState(false);
  const [recipient, setRecipient] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function handleParse(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      const result = await parseTask(taskInput.trim(), tone);
      setParsedTask(result.task);
      setEmailDraft(result.email_draft);
      setRequiresConfirmation(result.requires_confirmation);
      setRecipient(
        result.email_draft ? extractRecipientHint(taskInput) : "",
      );
    } catch (err) {
      setParsedTask(null);
      setEmailDraft(null);
      setRequiresConfirmation(false);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleSend() {
    if (!emailDraft) return;

    setError("");
    setSuccess("");
    setSending(true);

    try {
      const result = await sendEmail({
        to: recipient.trim(),
        subject: emailDraft.subject,
        body: emailDraft.body,
      });
      setSuccess(result.detail || "Email sent successfully.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="page">
      <header className="header">
        <h1>AI Email Agent</h1>
        <p>Describe a task, review the draft, then confirm before sending.</p>
      </header>

      <main className="layout">
        <section className="card">
          <h2>Task Input</h2>
          <form onSubmit={handleParse} className="form">
            <label htmlFor="task-input">What do you need to do?</label>
            <textarea
              id="task-input"
              value={taskInput}
              onChange={(event) => setTaskInput(event.target.value)}
              placeholder="Remind John to submit report by Friday"
              rows={4}
              required
            />

            <label htmlFor="tone">Email tone</label>
            <select
              id="tone"
              value={tone}
              onChange={(event) => setTone(event.target.value)}
            >
              {TONE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>

            <button type="submit" disabled={loading || !taskInput.trim()}>
              {loading ? "Parsing..." : "Parse Task"}
            </button>
          </form>
        </section>

        {parsedTask && (
          <section className="card">
            <h2>Parsed Task</h2>
            <dl className="details">
              <div>
                <dt>Task</dt>
                <dd>{parsedTask.task}</dd>
              </div>
              <div>
                <dt>Due Date</dt>
                <dd>{parsedTask.due_date || "None"}</dd>
              </div>
              <div>
                <dt>Email Intent</dt>
                <dd>{parsedTask.email_intent ? "Yes" : "No"}</dd>
              </div>
            </dl>
          </section>
        )}

        {emailDraft && (
          <section className="card">
            <h2>Email Draft</h2>
            <div className="field">
              <label htmlFor="recipient">To</label>
              <input
                id="recipient"
                type="email"
                value={recipient}
                onChange={(event) => setRecipient(event.target.value)}
                placeholder="john@example.com"
                required
              />
            </div>
            <div className="field">
              <label htmlFor="subject">Subject</label>
              <input
                id="subject"
                type="text"
                value={emailDraft.subject}
                onChange={(event) =>
                  setEmailDraft({ ...emailDraft, subject: event.target.value })
                }
              />
            </div>
            <div className="field">
              <label htmlFor="body">Body</label>
              <textarea
                id="body"
                value={emailDraft.body}
                onChange={(event) =>
                  setEmailDraft({ ...emailDraft, body: event.target.value })
                }
                rows={10}
              />
            </div>

            {requiresConfirmation && (
              <button
                type="button"
                className="primary"
                onClick={handleSend}
                disabled={sending || !recipient.trim()}
              >
                {sending ? "Sending..." : "Confirm & Send"}
              </button>
            )}
          </section>
        )}

        {error && <div className="alert error">{error}</div>}
        {success && <div className="alert success">{success}</div>}
      </main>
    </div>
  );
}
