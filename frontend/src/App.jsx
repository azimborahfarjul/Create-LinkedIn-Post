
import { useEffect, useState } from "react";
import {
  AlertCircle,
  Check,
  Copy,
  LoaderCircle,
  Moon,
  RotateCcw,
  Sun,
} from "lucide-react";
import "./App.css";

// Use Render backend in production and localhost during local development.
const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

function App() {
  const [topic, setTopic] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const [theme, setTheme] = useState(() => {
    const savedTheme = window.localStorage.getItem("post-draft-theme");

    if (savedTheme === "light" || savedTheme === "dark") {
      return savedTheme;
    }

    return window.matchMedia?.("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  });

  useEffect(() => {
    window.localStorage.setItem("post-draft-theme", theme);

    const themeColor = document.querySelector(
      'meta[name="theme-color"]'
    );

    if (themeColor) {
      themeColor.content =
        theme === "dark" ? "#191b1a" : "#f6f5f1";
    }
  }, [theme]);

  const generatePost = async (event) => {
    event?.preventDefault();

    if (!topic.trim()) {
      setError("Add an idea for your post first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);
    setCopied(false);

    try {
      const response = await fetch(`${API_URL}/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          topic: topic.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Couldn't write the post. Please try again."
        );
      }

      setResult(data);
    } catch (err) {
      console.error("Post generation error:", err);

      if (err instanceof TypeError) {
        setError(
          "Unable to connect to the server. Please check your connection or try again."
        );
      } else {
        setError(
          err.message || "Something went wrong. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const copyPost = async () => {
    if (!result?.draft) return;

    try {
      await navigator.clipboard.writeText(result.draft);

      setCopied(true);

      window.setTimeout(() => {
        setCopied(false);
      }, 2000);
    } catch {
      setError(
        "Couldn't copy the post. You can still select and copy the text."
      );
    }
  };

  return (
    <div className="app-shell" data-theme={theme}>
      <header className="site-header">
        <a
          className="wordmark"
          href="#top"
          aria-label="Post draft home"
        >
          post draft<span>.</span>
        </a>

        <div
          className="theme-switch"
          role="group"
          aria-label="Color theme"
        >
          <button
            className={
              theme === "light"
                ? "theme-option active"
                : "theme-option"
            }
            type="button"
            aria-pressed={theme === "light"}
            onClick={() => setTheme("light")}
          >
            <Sun size={15} />
            Light
          </button>

          <button
            className={
              theme === "dark"
                ? "theme-option active"
                : "theme-option"
            }
            type="button"
            aria-pressed={theme === "dark"}
            onClick={() => setTheme("dark")}
          >
            <Moon size={15} />
            Dark
          </button>
        </div>
      </header>

      <main className="main-content" id="top">
        <section className="intro">
          <p className="eyebrow">LINKEDIN POST WRITER</p>

          <h1>Start with an idea.</h1>

          <p className="intro-copy">
            Share a thought, a lesson, or something you've been
            working on. We'll turn it into a first draft you can
            make your own.
          </p>
        </section>

        <form
          className="writing-card"
          onSubmit={generatePost}
        >
          <label htmlFor="topic">
            What would you like to write about?
          </label>

          <textarea
            id="topic"
            className="topic-input"
            placeholder="A small lesson from a project that didn't go to plan..."
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
            disabled={loading}
          />

          <div className="form-footer">
            <span className="form-hint">
              A sentence or two is plenty.
            </span>

            <button
              className="generate-button"
              type="submit"
              disabled={loading || !topic.trim()}
            >
              {loading ? (
                <>
                  <LoaderCircle size={16} className="spin" />
                  Writing...
                </>
              ) : (
                "Draft my post"
              )}
            </button>
          </div>
        </form>

        {error && (
          <div className="error-message" role="alert">
            <AlertCircle size={17} aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <p className="writing-note" role="status">
            Putting your first draft together...
          </p>
        )}

        {result && !loading && (
          <section
            className="result-card"
            aria-labelledby="draft-heading"
          >
            <div className="result-heading">
              <h2 id="draft-heading">Your draft</h2>

              <span>
                Give it a read and make it yours.
              </span>
            </div>

            <div className="post-content">
              {result.draft}
            </div>

            {result.approved && (
              <p className="review-note">
                <span>Review approved</span>
                Your post passed the review.
              </p>
            )}

            {!result.approved && result.feedback && (
              <p className="review-note">
                <span>One thing to revisit</span>
                {result.feedback}
              </p>
            )}

            <div className="post-actions">
              <button
                className="copy-button"
                type="button"
                onClick={copyPost}
              >
                {copied ? (
                  <Check size={16} />
                ) : (
                  <Copy size={16} />
                )}

                {copied ? "Copied" : "Copy draft"}
              </button>

              <button
                className="retry-button"
                type="button"
                onClick={generatePost}
                disabled={loading}
              >
                <RotateCcw size={15} />
                Try another version
              </button>
            </div>

            <p className="form-hint">
              Review attempts: {result.attempts}/5
            </p>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
