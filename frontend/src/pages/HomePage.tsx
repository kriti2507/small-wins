import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import type { DateRange } from "../types";
import { getTopics, getEntries } from "../api/client";
import { scoreEntries } from "../lib/scoring";
import { isoDate } from "../lib/dates";
import Capsule, { type CapsuleTopicData } from "../components/Capsule";
import AspectGrid from "../components/AspectGrid";
import TopicForm from "../components/TopicForm";
import BackgroundDoodles from "../components/BackgroundDoodles";
import AccountMenu from "../components/AccountMenu";
import MonthPicker from "../components/MonthPicker";
import { useAuth } from "../auth";
import { ALL_TIPS, homeTip } from "../lib/tips";
import TipBubble from "../components/TipBubble";
import ConnectorUrl from "../components/ConnectorUrl";
import StarterPicker from "../components/StarterPicker";
import QuickAdd from "../components/QuickAdd";
import DailyPrompt from "../components/DailyPrompt";
import ShareCard from "../components/ShareCard";
import { shouldPrompt, promptedDay, markPrompted } from "../lib/dailyPrompt";
import { loggedOn } from "../lib/tapLog";
import { buttonColorFor } from "../lib/palette";
import { browserStorage } from "../lib/source";

// "YYYY-MM" for the month `delta` months away from `month`.
function shiftMonth(month: string, delta: number): string {
  const [y, m] = month.split("-").map(Number);
  return isoDate(new Date(y, m - 1 + delta, 1)).slice(0, 7);
}

// First through last day of a "YYYY-MM" month.
function monthRange(month: string): DateRange {
  const [y, m] = month.split("-").map(Number);
  return { start: `${month}-01`, end: isoDate(new Date(y, m, 0)) };
}

export default function HomePage() {
  const [topicsData, setTopicsData] = useState<CapsuleTopicData[]>([]);
  // An empty list means "not loaded yet" until this flips; after it, it means a
  // brand-new account that hasn't picked its topics.
  const [loaded, setLoaded] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const thisMonth = isoDate(new Date()).slice(0, 7);
  const [month, setMonth] = useState(thisMonth);
  const { user, markTipsSeen } = useAuth();
  const firstTileRef = useRef<HTMLDivElement>(null);
  const avatarRef = useRef<HTMLButtonElement>(null);
  const [gridBusy, setGridBusy] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  // The daily prompt is decided once, on the first load: saving from it
  // reloads the data, and must not close it before Undo has had its chance.
  const [prompting, setPrompting] = useState(false);
  const [sharing, setSharing] = useState(false);
  const promptChecked = useRef(false);
  const today = isoDate(new Date());
  const entryCount = topicsData.reduce((n, d) => n + d.entries.length, 0);
  // Hide the home tips while the add-topic form is open, a tile is being
  // edited/confirming delete, or the account menu is open.
  const busy = showForm || gridBusy || menuOpen || prompting || sharing;
  const tip = user ? homeTip(user.tips_seen, topicsData.length, entryCount, busy) : null;
  const skipAll = () => markTipsSeen(ALL_TIPS);

  function load() {
    getTopics().then((topics) =>
      Promise.all(
        topics.map((topic, colorIndex) =>
          getEntries(topic.slug).then((entries) => {
            // Score over the topic's full entry set so a box's shade matches
            // the topic page, then index by entry id.
            const scores = scoreEntries(topic, entries);
            const scoreById: Record<number, number> = {};
            entries.forEach((e, i) => (scoreById[e.id] = scores[i]));
            return { topic, colorIndex, entries, scoreById };
          }),
        ),
      ).then((data) => {
        setTopicsData(data);
        setLoaded(true);
        // A brand-new account has no aspects until it picks its starters;
        // decide on the load after that, so it opens right away for them.
        if (!promptChecked.current && data.length > 0) {
          promptChecked.current = true;
          const storage = browserStorage();
          const open = shouldPrompt({
            topicCount: data.length,
            loggedToday: data.some((d) => loggedOn(d.entries, today)),
            promptedDay: promptedDay(storage),
            today,
          });
          if (open) {
            markPrompted(storage, today);
            setPrompting(true);
          }
        }
      }),
    );
  }

  useEffect(() => {
    document.title = "Small Wins";
    load();
  }, []);

  if (loaded && topicsData.length === 0) {
    return (
      <>
        <BackgroundDoodles />
        <AccountMenu triggerRef={avatarRef} onOpenChange={setMenuOpen} />
        <h1>Small Wins</h1>
        <StarterPicker onDone={load} />
      </>
    );
  }

  return (
    <>
      <BackgroundDoodles />
      <AccountMenu triggerRef={avatarRef} onOpenChange={setMenuOpen} />
      <h1>Small Wins</h1>
      <p className="intro">
        A little diary for the good things. Track the small wins across the
        different parts of your life, and watch each one fill in over time.
      </p>

      {topicsData.length > 0 && <QuickAdd topics={topicsData.map((d) => d.topic)} onSaved={load} />}

      <section className="capsule">
        <div className="capsule-head">
          <h2>Time Capsule</h2>
          <div className="capsule-controls">
            <button type="button" className="preset" aria-label="Previous month" onClick={() => setMonth(shiftMonth(month, -1))}>
              ‹
            </button>
            <MonthPicker value={month} onChange={setMonth} thisMonth={thisMonth} />
            <button type="button" className="preset" aria-label="Next month" onClick={() => setMonth(shiftMonth(month, 1))}>
              ›
            </button>
            {month !== thisMonth && (
              <button type="button" className="preset" onClick={() => setMonth(thisMonth)}>
                Today
              </button>
            )}
            <button type="button" className="preset capsule-share" onClick={() => setSharing(true)}>
              Share
            </button>
          </div>
        </div>
        <div>
          <Capsule topicsData={topicsData} range={monthRange(month)} />
        </div>
      </section>

      <AspectGrid
        topicsData={topicsData}
        onAddMore={() => setShowForm(true)}
        onChanged={load}
        firstTileRef={firstTileRef}
        highlightFirst={tip === "starter"}
        onBusyChange={setGridBusy}
      />

      {showForm && (
        <TopicForm
          onSaved={() => {
            setShowForm(false);
            load();
          }}
          onCancel={() => setShowForm(false)}
        />
      )}

      {sharing && <ShareCard topicsData={topicsData} month={month} onClose={() => setSharing(false)} />}

      {prompting && (
        <DailyPrompt
          topics={topicsData.map(({ topic, colorIndex, entries }) => ({
            topic,
            tint: buttonColorFor(topic, colorIndex),
            doneToday: loggedOn(entries, today),
          }))}
          onSaved={load}
          onClose={() => setPrompting(false)}
        />
      )}

      {tip === "starter" && (
        <TipBubble
          anchor={firstTileRef}
          label="Tip: your starter aspects"
          onDismiss={() => markTipsSeen(["starter"])}
          onSkipAll={skipAll}
        >
          <p>
            These are your starter aspects. Use ⋯ to rename or delete them,
            or <strong>+ Add more</strong> to track something of your own.
          </p>
        </TipBubble>
      )}
      {tip === "connect" && (
        <TipBubble
          anchor={avatarRef}
          label="Tip: connect Claude or ChatGPT"
          onDismiss={() => markTipsSeen(["connect"])}
          onSkipAll={skipAll}
        >
          <p>
            Want to log wins from Claude or ChatGPT? Add Small Wins as a custom
            connector with this URL:
          </p>
          <ConnectorUrl origin={window.location.origin} />
          <p>
            It's always under{" "}
            <Link to="/apps" onClick={() => markTipsSeen(["connect"])}>Connected apps</Link>{" "}
            in your account menu.
          </p>
        </TipBubble>
      )}
    </>
  );
}
