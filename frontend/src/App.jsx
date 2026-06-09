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

function formatDueDate(isoDate) {
  const date = new Date(`${isoDate}T00:00:00`);
  return new Intl.DateTimeFormat("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

function Spinner({ label }) {
  return (
    <span className="spinner-wrap" aria-hidden="true">
      <span className="spinner" />
      {label && <span className="spinner-label">{label}</span>}
    </span>
  );
}

function StatusMessage({ type, title, message, onDismiss }) {
  return (
    <div className={`alert ${type}`} role="alert" aria-live="polite">
      <div className="alert-content">
        <strong>{title}</strong>
        <p>{message}</p>
      </div>
      {onDismiss && (
        <button
          type="button"
          className="alert-dismiss"
          onClick={onDismiss}
          aria-label="Dismiss message"
        >
          ×
        </button>
      )}
    </div>
  );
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

  function clearMessages() {
    setError("");
    setSuccess("");
  }

  async function handleParse(event) {
    event.preventDefault();
    clearMessages();
    setLoading(true);

    try {
      const result = await parseTask(taskInput.trim(), tone);
      setParsedTask(result.task);
      setEmailDraft(result.email_draft);
      setRequiresConfirmation(result.requires_confirmation);
      setRecipient(
        result.email_draft ? extractRecipientHint(taskInput) : "",
      );

      if (result.requires_confirmation) {
        setSuccess(
          "Task parsed and email draft generated. Review everything before sending.",
        );
      } else {
        setSuccess("Task parsed successfully. No email action is required.");
      }
    } catch (err) {
      setParsedTask(null);
      setEmailDraft(null);
      setRequiresConfirmation(false);
      setError(err.message || "Unable to parse task. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSend() {
    if (!emailDraft) return;

    clearMessages();
    setSending(true);

    try {
      const result = await sendEmail({
        to: recipient.trim(),
        subject: emailDraft.subject,
        body: emailDraft.body,
      });
      const detail = result.detail || "Email sent successfully.";
      const reference = result.message_id
        ? `${detail} Message ID: ${result.message_id}`
        : detail;
      setSuccess(reference);
    } catch (err) {
      setError(
        err.message ||
          "Unable to send email. Check the recipient and Gmail authentication.",
      );
    } finally {
      setSending(false);
    }
  }

  const isBusy = loading || sending;

  return (
    <div className="page">
      <header className="header">
        <h1>AI Email Agent</h1>
        <p>Describe a task, review the draft, then confirm before sending.</p>
      </header>

      <main className="layout">
        {error && (
          <StatusMessage
            type="error"
            title="Something went wrong"
            message={error}
            onDismiss={clearMessages}
          />
        )}
        {success && (
          <StatusMessage
            type="success"
            title="Success"
            message={success}
            onDismiss={clearMessages}
          />
        )}

        <section className={`card ${loading ? "card-loading" : ""}`}>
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
              disabled={isBusy}
            />

            <label htmlFor="tone">Email tone</label>
            <select
              id="tone"
              value={tone}
              onChange={(event) => setTone(event.target.value)}
              disabled={isBusy}
            >
              {TONE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>

            <button type="submit" disabled={isBusy || !taskInput.trim()}>
              {loading ? (
                <>
                  <Spinner />
                  Parsing task...
                </>
              ) : (
                "Parse Task"
              )}
            </button>
          </form>

          {loading && (
            <div className="loading-overlay" aria-live="polite">
              <Spinner label="Analyzing your task..." />
            </div>
          )}
        </section>

        {parsedTask && (
          <section className="card">
            <h2>Parsed Task</h2>

            {parsedTask.due_date ? (
              <div className="due-date-highlight">
                <span className="due-date-label">Detected due date</span>
                <strong className="due-date-value">
                  {formatDueDate(parsedTask.due_date)}
                </strong>
                <span className="due-date-meta">{parsedTask.due_date}</span>
              </div>
            ) : (
              <div className="due-date-empty">No due date detected</div>
            )}

            <dl className="details">
              <div>
                <dt>Task</dt>
                <dd>{parsedTask.task}</dd>
              </div>
              <div>
                <dt>Email Intent</dt>
                <dd>{parsedTask.email_intent ? "Yes" : "No"}</dd>
              </div>
            </dl>
          </section>
        )}

        {emailDraft && requiresConfirmation && (
          <StatusMessage
            type="warning"
            title="Email will be sent"
            message={`Confirming will send this email to ${
              recipient.trim() || "the recipient you enter"
            } via Gmail. Please review the draft carefully before proceeding.`}
          />
        )}

        {emailDraft && (
          <section className={`card ${sending ? "card-loading" : ""}`}>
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
                disabled={isBusy}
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
                disabled={isBusy}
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
                disabled={isBusy}
              />
            </div>

            {requiresConfirmation && (
              <button
                type="button"
                className="primary"
                onClick={handleSend}
                disabled={isBusy || !recipient.trim()}
              >
                {sending ? (
                  <>
                    <Spinner />
                    Sending email...
                  </>
                ) : (
                  "Confirm & Send"
                )}
              </button>
            )}

            {sending && (
              <div className="loading-overlay" aria-live="polite">
                <Spinner label="Sending via Gmail..." />
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
