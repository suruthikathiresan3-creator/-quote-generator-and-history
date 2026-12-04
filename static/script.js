const quoteCard = document.querySelector(".quote-card");
const quoteContent = document.querySelector("#quote-content");
const quoteText = document.querySelector("#quote-text");
const quoteAuthor = document.querySelector("#quote-author");
const savedNote = document.querySelector("#saved-note");
const quoteError = document.querySelector("#quote-error");
const generateButton = document.querySelector("#generate-button");
const buttonLabel = generateButton.querySelector(".button-label");
const historyList = document.querySelector("#history-list");
const historyCount = document.querySelector("#history-count");
const historyError = document.querySelector("#history-error");
const refreshButton = document.querySelector("#refresh-button");
const clearButton = document.querySelector("#clear-button");

let historySize = 0;
let quoteIsLoading = false;

async function requestJson(url, options = {}) {
  let response;
  try {
    response = await fetch(url, {
      ...options,
      headers: { Accept: "application/json", ...options.headers },
    });
  } catch {
    throw new Error("Could not reach the server. Check your internet connection and try again.");
  }

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("The server returned an unexpected response. Please try again.");
  }

  if (!response.ok) {
    throw new Error(data.error || "Something went wrong. Please try again.");
  }
  return data;
}

function updateClearButton() {
  clearButton.disabled = historySize === 0 || quoteIsLoading;
}

function setQuoteLoading(isLoading) {
  quoteIsLoading = isLoading;
  quoteCard.classList.toggle("is-loading", isLoading);
  quoteCard.setAttribute("aria-busy", String(isLoading));
  generateButton.disabled = isLoading;
  buttonLabel.textContent = isLoading ? "Finding a quote…" : "Generate new quote";
  updateClearButton();
}

async function generateQuote() {
  if (quoteIsLoading) return;

  quoteError.hidden = true;
  setQuoteLoading(true);
  savedNote.textContent = "Fetching a fresh thought…";

  try {
    const quote = await requestJson("/api/quote");
    const savedQuote = await requestJson("/api/save-quote", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quote: quote.quote, author: quote.author }),
    });

    quoteText.textContent = savedQuote.quote;
    quoteAuthor.textContent = savedQuote.author;
    savedNote.textContent = `Saved ${formatTimestamp(savedQuote.created_at)}`;
    quoteContent.animate(
      [{ opacity: 0, transform: "translateY(5px)" }, { opacity: 1, transform: "translateY(0)" }],
      { duration: 280, easing: "ease-out" },
    );
    await loadHistory();
  } catch (error) {
    quoteError.textContent = error.message;
    quoteError.hidden = false;
    savedNote.textContent = "This quote was not saved.";
  } finally {
    setQuoteLoading(false);
  }
}

function formatTimestamp(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "time unavailable";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function renderHistory(quotes) {
  historyList.replaceChildren();
  historySize = quotes.length;
  historyCount.textContent = String(historySize);

  if (quotes.length === 0) {
    const emptyMessage = document.createElement("p");
    emptyMessage.className = "history-message";
    emptyMessage.textContent = "Your saved quotes will find a home here. Generate a quote to begin.";
    historyList.append(emptyMessage);
    updateClearButton();
    return;
  }

  const entries = document.createDocumentFragment();
  for (const quote of quotes) {
    const entry = document.createElement("article");
    entry.className = "history-entry";

    const topline = document.createElement("div");
    topline.className = "entry-topline";
    const author = document.createElement("p");
    author.className = "entry-author";
    author.textContent = quote.author;
    const time = document.createElement("time");
    time.className = "entry-time";
    time.dateTime = quote.created_at;
    time.textContent = formatTimestamp(quote.created_at);
    topline.append(author, time);

    const text = document.createElement("p");
    text.className = "entry-quote";
    text.textContent = `“${quote.quote}”`;
    entry.append(topline, text);
    entries.append(entry);
  }
  historyList.append(entries);
  updateClearButton();
}

async function loadHistory() {
  historyError.hidden = true;
  historyList.setAttribute("aria-busy", "true");
  refreshButton.disabled = true;
  if (historySize === 0) {
    historyList.replaceChildren();
    const loadingMessage = document.createElement("p");
    loadingMessage.className = "history-message";
    loadingMessage.textContent = "Gathering your history…";
    historyList.append(loadingMessage);
  }

  try {
    const data = await requestJson("/api/history");
    renderHistory(data.quotes);
  } catch (error) {
    historyError.textContent = error.message;
    historyError.hidden = false;
    if (historySize === 0) {
      historyList.replaceChildren();
      const message = document.createElement("p");
      message.className = "history-message";
      message.textContent = "History could not be loaded. Use Refresh to try again.";
      historyList.append(message);
    }
  } finally {
    historyList.setAttribute("aria-busy", "false");
    refreshButton.disabled = false;
    updateClearButton();
  }
}

async function clearHistory() {
  if (historySize === 0 || quoteIsLoading) return;
  const confirmed = window.confirm("Clear all saved quotes? This cannot be undone.");
  if (!confirmed) return;

  clearButton.disabled = true;
  historyError.hidden = true;
  try {
    await requestJson("/api/history", { method: "DELETE" });
    renderHistory([]);
    savedNote.textContent = "Your history has been cleared.";
  } catch (error) {
    historyError.textContent = error.message;
    historyError.hidden = false;
    updateClearButton();
  }
}

generateButton.addEventListener("click", generateQuote);
refreshButton.addEventListener("click", loadHistory);
clearButton.addEventListener("click", clearHistory);

loadHistory();
generateQuote();