import { useEffect, useMemo, useState } from "react";

type Item = {
  name: string | null;
  quantity: number | null;
  unit_price: number | null;
  amount: number | null;
};

type Receipt = {
  id: string;
  receipt_date: string;
  store_name: string | null;
  items: Item[];
  total_amount: number | null;
};

type CalendarResponse = {
  month: string;
  days: Record<string, Receipt[]>;
};

type AppProps = {
  initialMonth?: string;
  onReview?: () => void;
};

function shiftMonth(month: string, amount: number) {
  const [year, value] = month.split("-").map(Number);
  const date = new Date(Date.UTC(year, value - 1 + amount, 1));
  return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, "0")}`;
}

function monthLabel(month: string) {
  const [year, value] = month.split("-").map(Number);
  return new Intl.DateTimeFormat("en-US", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, value - 1, 1)));
}

function CalendarView({ initialMonth = "2026-11", onReview }: AppProps) {
  const [month, setMonth] = useState(initialMonth);
  const [calendar, setCalendar] = useState<CalendarResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(false);
    fetch(`/calendar?month=${month}`)
      .then((response) => {
        if (!response.ok) throw new Error("calendar request failed");
        return response.json() as Promise<CalendarResponse>;
      })
      .then((value) => {
        if (active) setCalendar(value);
      })
      .catch(() => {
        if (active) {
          setCalendar(null);
          setError(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [month]);

  const dates = useMemo(() => {
    const [year, value] = month.split("-").map(Number);
    const count = new Date(Date.UTC(year, value, 0)).getUTCDate();
    return Array.from({ length: count }, (_, index) => `${month}-${String(index + 1).padStart(2, "0")}`);
  }, [month]);

  const receipts = calendar ? Object.values(calendar.days).flat() : [];

  return (
    <main aria-label="Receipt Calendar">
      <header>
        <button type="button" aria-label="review receipt" onClick={onReview}>
          Review receipt
        </button>
        <button aria-label="previous month" onClick={() => setMonth(shiftMonth(month, -1))}>
          Previous
        </button>
        <h1>{monthLabel(month)}</h1>
        <button aria-label="next month" onClick={() => setMonth(shiftMonth(month, 1))}>
          Next
        </button>
      </header>

      {loading && <p>Loading calendar...</p>}
      {error && <p role="alert">Unable to load calendar.</p>}
      {!loading && !error && (
        <>
          <div aria-label="weekdays">
            {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((day) => <span key={day}>{day}</span>)}
          </div>
          <section aria-label="calendar dates">
            {dates.map((date) => {
              const dayReceipts = calendar?.days[date] ?? [];
              return (
                <button key={date} aria-label={date} onClick={() => setSelectedDate(date)}>
                  <span>{Number(date.slice(-2))}</span>
                  {dayReceipts.map((receipt) => (
                    <article key={receipt.id}>
                      <strong>{receipt.store_name ?? "Unnamed store"}</strong>
                      <span>{receipt.total_amount?.toLocaleString("en-US") ?? "—"}</span>
                      {receipt.items.map((item) => <small key={`${receipt.id}-${item.name}`}>{item.name ?? "Unnamed item"}</small>)}
                    </article>
                  ))}
                </button>
              );
            })}
          </section>
          {receipts.length === 0 && <p>No confirmed receipts.</p>}
          {selectedDate && <p>Selected date: {selectedDate}</p>}
        </>
      )}
    </main>
  );
}

type ViewProps = AppProps & { initialView?: "calendar" | "upload" };

function UploadView() {
  const [draft, setDraft] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState(false);
  const [confirmed, setConfirmed] = useState(false);

  async function analyze(file: File) {
    setError(false);
    setConfirmed(false);
    const form = new FormData();
    form.append("image", file);
    try {
      const response = await fetch("/receipts/analyze", { method: "POST", body: form });
      if (!response.ok) throw new Error("analysis failed");
      setDraft(await response.json());
    } catch {
      setDraft(null);
      setError(true);
    }
  }

  async function confirm() {
    if (!draft) return;
    try {
      const response = await fetch("/receipts/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(draft),
      });
      if (!response.ok) throw new Error("confirmation failed");
      setDraft(await response.json());
      setConfirmed(true);
    } catch {
      setError(true);
    }
  }

  return (
    <main aria-label="Receipt Review">
      <h1>Receipt Review</h1>
      <label>
        Receipt image
        <input
          aria-label="Receipt image"
          type="file"
          accept="image/jpeg,image/png"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void analyze(file);
          }}
        />
      </label>
      {error && <p role="alert">Unable to analyze receipt.</p>}
      {draft && (
        <section aria-label="receipt draft">
          <p>{confirmed ? "Confirmed" : "Draft"}</p>
          <label>
            Store name
            <input
              aria-label="Store name"
              value={String(draft.store_name ?? "")}
              disabled={confirmed}
              onChange={(event) => setDraft({ ...draft, store_name: event.target.value })}
            />
          </label>
          <p>{String(draft.receipt_date ?? "Date unavailable")}</p>
          <button type="button" onClick={() => void confirm()} disabled={confirmed}>
            Confirm receipt
          </button>
        </section>
      )}
    </main>
  );
}

export default function App({ initialMonth = "2026-11", initialView = "calendar" }: ViewProps) {
  const [view, setView] = useState(initialView);
  if (view === "upload") return <UploadView />;
  return <CalendarView initialMonth={initialMonth} onReview={() => setView("upload")} />;
}
