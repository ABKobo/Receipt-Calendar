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

export default function App({ initialMonth = "2026-11" }: AppProps) {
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
