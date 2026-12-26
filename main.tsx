"use client";
import { useEffect, useState } from "react";
import {
  Castle,
  CalendarDays,
  BookOpen,
  Shield,
  GraduationCap,
  KeyRound,
  Plus,
  X,
  FlaskConical,
  WandSparkles,
  Leaf,
  HeartPulse,
  Moon,
  Feather,
  MapPin,
  UserRound,
  Clock3,
  Menu,
  ChevronRight,
  Trophy,
  Sun,
} from "lucide-react";
const days = [
  "Montag",
  "Dienstag",
  "Mittwoch",
  "Donnerstag",
  "Freitag",
  "Samstag",
  "Sonntag",
];
const houses = ["Gryffendor", "Slytheryn", "Ravenklaue", "Huffelpuff"];
const traits = [
  "Mut · Entschlossenheit",
  "Ehrgeiz · List",
  "Weisheit · Kreativität",
  "Treue · Geduld",
];
const names = ["Übersicht", "Stundenplan", "Fächer", "Professoren", "Häuser"];
const icons = [Castle, CalendarDays, BookOpen, GraduationCap, Shield];
const symbols = [
  FlaskConical,
  WandSparkles,
  Leaf,
  HeartPulse,
  Moon,
  Feather,
  Shield,
  Sun,
];
const subjects = [
  "Zaubertränke",
  "Zauberkunst",
  "Kräuterkunde",
  "Heilzauber",
  "Astronomie",
  "Verwandlung",
  "Verteidigung",
  "Wahrsagen",
];
const teachers = [
  "Prof. Blackwood",
  "Prof. Elara Vale",
  "Prof. Greenhill",
  "Prof. Whitmore",
  "Prof. Nightwell",
  "Prof. Ashford",
  "Prof. Crowley",
  "Prof. Rowena Bell",
];
const rooms = [
  "Kerker 3",
  "Saal 204",
  "Gewächshaus 1",
  "Krankenflügel",
  "Astronomieturm",
  "Westflügel",
  "Duellsaal",
  "Nordturm",
];
const types = ["Theorie", "Praxis", "Prüfung", "Exkursion", "AG"];
const grades = [
  "Alle Stufen",
  ...Array.from({ length: 7 }, (_, i) => i + 1 + ". Stufe"),
];
const initial = {
  points: [1240, 1185, 1090, 975],
  subjects,
  teachers,
  types,
  grades,
  lessons: days.flatMap((_, d) =>
    [0, 1, 2, 3].map((i) => {
      const j = (i + d * 3) % 8;
      return {
        day: d,
        time: 16 + i + ":00",
        end: 16 + i + ":45",
        subject: subjects[j],
        teacher: teachers[j],
        room: rooms[j],
        grade: grades[i % 3 === 0 ? 0 : i],
        type: types[i % 2],
      };
    }),
  ),
};
type Lesson = (typeof initial.lessons)[number];
import { api, publish, cloud } from "./backend";
import { createRoot } from "react-dom/client";
export default function Page() {
  const [data, set] = useState(initial),
    [account, user] = useState<any>({ locked: cloud }),
    [view, V] = useState(0),
    [day, D] = useState(0),
    [date, T] = useState(""),
    [modal, M] = useState(""),
    [house, H] = useState(0),
    [idx, I] = useState(-1),
    [lesson, L] = useState<Lesson>(initial.lessons[0]),
    [filter, F] = useState(grades[0]),
    [menu, N] = useState(false),
    [error, E] = useState(""),
    [busy, B] = useState(false),
    [sent, S] = useState(false);
  const { points, lessons, subjects: subs, teachers: profs } = data;
  function open(m = "") {
    E("");
    M(m);
    N(false);
  }
  function accept(r: any) {
    if (r.error) {
      E(r.error);
      return;
    }
    user(r);
    if (r.data) set(r.data);
    open(r.locked ? "Zugang" : "");
  }
  useEffect(() => {
    const now = new Date(),
      format = (opts: Intl.DateTimeFormatOptions) =>
        now.toLocaleDateString("de-DE", { ...opts, timeZone: "Europe/Berlin" });
    D(days.indexOf(format({ weekday: "long" })));
    T(
      format({
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric",
      }),
    );
    api("load").then(accept);
  }, []);
  async function save(next: typeof data) {
    if (!account.admin) return open("Zugang");
    B(true);
    accept(await api("save", { data: next, rev: account.rev }));
    B(false);
  }
  function edit(i = -1, subject = subs[0], teacher = "") {
    const j = subs.indexOf(subject);
    I(i);
    L(
      lessons[i] || {
        ...initial.lessons[0],
        day,
        time: "20:00",
        end: "20:45",
        subject,
        teacher: teacher || profs[j] || profs[0],
        room: rooms[j] || "",
      },
    );
    open(i < 0 ? "Unterricht eintragen" : "Unterrichtsdetails");
  }
  function go(n: number) {
    V(n);
    open();
    window.scrollTo(0, 0);
  }
  const current = lessons
    .filter(
      (l) =>
        l.day === day &&
        (filter === grades[0] || l.grade === filter || l.grade === grades[0]),
    )
    .sort((a, b) => a.time.localeCompare(b.time));
  const access = modal === "Zugang";
  const locked = account.locked,
    reader = !account.admin;
  const group = view === 2 ? subs : profs;
  if (locked)
    return (
      <div className="login">
        <h1>Lumiro</h1>
        {modal === "Zugang" ? (
          dialog()
        ) : (
          <button className="gold" onClick={() => open("Zugang")}>
            Zugang
          </button>
        )}
      </div>
    );
  return (
    <>
      <header>
        <div className="wrap bar">
          <button className="brand" onClick={() => go(0)}>
            <span className="logo">L</span>LUMIRO
          </button>
          <nav className={menu ? "show" : ""}>
            {names.map((n, i) => {
              const Icon = icons[i];
              return (
                <button
                  key={n}
                  className={view === i ? "active" : ""}
                  onClick={() => go(i)}
                >
                  <Icon />
                  {n}
                </button>
              );
            })}
          </nav>
          <button className="access" onClick={() => open("Zugang")}>
            <KeyRound />
            Zugang
          </button>
          <button className="burger" aria-label="Menü" onClick={() => N(!menu)}>
            <Menu />
          </button>
        </div>
      </header>
      {!view && (
        <section className="hero">
          <div className="wrap">
            <div className="kicker">
              <i /> HOGWARTS LEGACY RP <i />
            </div>
            <h1>
              Willkommen in <em>Lumiro</em>
            </h1>
            <p>
              <CalendarDays />
              {date}
            </p>
          </div>
        </section>
      )}
      <main className="wrap">
        {error && !modal && <p role="alert">{error}</p>}
        {(view === 0 || view === 4) && (
          <>
            {view === 4 && (
              <h2>
                <Shield />
                Die vier Häuser
              </h2>
            )}
            <div className="houses">
              {houses.map((name, i) => (
                <button
                  className={"house c" + i}
                  key={name}
                  onClick={() => {
                    H(i);
                    open(name);
                  }}
                >
                  <span
                    className="crest"
                    style={{ backgroundPosition: (i * 100) / 3 + "% center" }}
                  />
                  <span>
                    {name}
                    <small>
                      <Trophy />
                      {points[i].toLocaleString("de-DE")} Punkte
                    </small>
                  </span>
                </button>
              ))}
            </div>
          </>
        )}
        {view <= 1 ? (
          <>
            <div className="title">
              <h2>
                <CalendarDays />
                Stundenplan
              </h2>
              <select
                aria-label="Stufe filtern"
                value={filter}
                onChange={(e) => F(e.target.value)}
              >
                {data.grades.map((g) => (
                  <option key={g}>{g}</option>
                ))}
              </select>
              {!reader && (
                <button className="gold" onClick={() => edit()}>
                  <Plus />
                  Unterricht eintragen
                </button>
              )}
            </div>
            <div className="schedule">
              <div className="days">
                {days.map((n, i) => (
                  <button
                    className={day === i ? "on" : ""}
                    key={n}
                    onClick={() => D(i)}
                  >
                    <span>{n}</span>
                    <b>{n.slice(0, 2)}</b>
                  </button>
                ))}
              </div>
              {current.map((l) => {
                const j = subs.indexOf(l.subject) % 8,
                  Icon = symbols[j] || BookOpen;
                return (
                  <button
                    key={lessons.indexOf(l)}
                    className="row"
                    onClick={() => edit(lessons.indexOf(l))}
                  >
                    <span className="time">
                      <Clock3 />
                      {l.time} – {l.end}
                    </span>
                    <strong>
                      <span className={"symbol s" + j}>
                        <Icon />
                      </span>
                      {l.subject}
                    </strong>
                    <span>
                      <UserRound />
                      {l.teacher}
                    </span>
                    <span>
                      <MapPin />
                      {l.room}
                    </span>
                    <small>{l.grade}</small>
                    <ChevronRight />
                  </button>
                );
              })}
              {!current.length && (
                <p className="empty">Kein Unterricht für diese Auswahl.</p>
              )}
            </div>
          </>
        ) : view === 4 ? (
          <div className="grid">
            {houses.map((n, i) => (
              <article key={n}>
                <h3>{n}</h3>
                {traits[i]}
              </article>
            ))}
          </div>
        ) : (
          <>
            <div className="title">
              <h2>
                {view === 2 ? <BookOpen /> : <GraduationCap />}
                {names[view]}
              </h2>
              {!reader && (
                <button
                  className="gold"
                  onClick={() => open("Kategorien verwalten")}
                >
                  <Plus />
                  Kategorien verwalten
                </button>
              )}
            </div>
            <div className="grid">
              {group.map((n, i) => {
                const Icon = view === 2 ? symbols[i % 8] : GraduationCap;
                return (
                  <button
                    disabled={reader}
                    className="tile"
                    key={n}
                    onClick={() =>
                      view === 2 ? edit(-1, n) : edit(-1, subs[i] || subs[0], n)
                    }
                  >
                    <Icon />
                    {n}
                    {!reader && <Plus />}
                  </button>
                );
              })}
            </div>
            <h3>Unterrichtsarten</h3>
            {data.types.join(" · ")}
            <h3>Schulstufen</h3>
            {data.grades.slice(1).join(" · ")}
          </>
        )}
      </main>
      {modal && dialog()}
    </>
  );
  function dialog() {
    return (
      <div
        className="veil"
        onMouseDown={(e) => {
          if (e.target === e.currentTarget && !locked && !busy) open();
        }}
      >
        <section
          className="dialog"
          role="dialog"
          aria-modal="true"
          aria-label={modal}
        >
          {!locked && (
            <button
              className="close"
              aria-label="Schließen"
              onClick={() => open()}
            >
              <X />
            </button>
          )}
          <h2>{modal}</h2>
          {access ? (
            <>
              {!cloud ? (
                <>
                  {account.admin ? (
                    <>
                      <p>
                        Lokaler Plan · Änderungen bleiben in diesem Browser.
                      </p>
                      <p>
                        Für deine Schüler kannst du den aktuellen Stand als
                        schreibgeschützte Webseite herunterladen. Lade sie als
                        index.html bei GitHub hoch und behalte deine
                        bearbeitbare Kopie.
                      </p>
                      <button className="gold" onClick={() => publish(data)}>
                        Schülerseite herunterladen
                      </button>
                      <button
                        style={{ marginTop: 16 }}
                        className="access"
                        onClick={() => publish(data, true)}
                      >
                        Bearbeitbare Kopie sichern
                      </button>
                    </>
                  ) : (
                    <p>
                      Schüleransicht · Dieser veröffentlichte Plan ist
                      schreibgeschützt.
                    </p>
                  )}
                </>
              ) : locked ? (
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    B(true);
                    E("");
                    const f = new FormData(e.currentTarget);
                    const r = sent
                      ? await api("verify", { code: f.get("code") })
                      : await api("send", { email: f.get("email") });
                    if (r.ok) accept(await api("load"));
                    else if (r.sent) S(true);
                    else E(r.error);
                    B(false);
                  }}
                >
                  <label>
                    E-Mail-Adresse
                    <input
                      type="email"
                      name="email"
                      autoComplete="email"
                      required
                      readOnly={sent}
                    />
                  </label>
                  {sent && (
                    <>
                      <p>Prüfe dein Postfach und gib den Einmalcode ein.</p>
                      <label>
                        E-Mail-Code
                        <input
                          name="code"
                          pattern="[0-9]{6,10}"
                          autoComplete="one-time-code"
                          inputMode="numeric"
                          required
                        />
                      </label>
                    </>
                  )}
                  <button disabled={busy} className="gold">
                    {sent ? "Bestätigen" : "Code per E-Mail senden"}
                  </button>
                  {sent && (
                    <button type="button" onClick={() => S(false)}>
                      Adresse ändern oder erneut senden
                    </button>
                  )}
                </form>
              ) : (
                <>
                  <p>{account.email}</p>
                  <p>
                    {account.admin
                      ? "Schulleitung · Bearbeitungsrechte"
                      : "Schülerzugang · Leserechte"}
                  </p>
                  <button
                    className="gold"
                    onClick={async () => {
                      await api("logout");
                      location.reload();
                    }}
                  >
                    Abmelden
                  </button>
                </>
              )}
            </>
          ) : modal === houses[house] ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const p = [...points];
                p[house] = Number(new FormData(e.currentTarget).get("points"));
                save({ ...data, points: p });
              }}
            >
              <p>{traits[house]}</p>
              <label>
                Hauspunkte
                <input
                  name="points"
                  type="number"
                  defaultValue={points[house]}
                  required
                  disabled={!account.admin}
                />
              </label>
              {account.admin && (
                <button disabled={busy} className="gold">
                  Speichern
                </button>
              )}
            </form>
          ) : modal === "Kategorien verwalten" ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget),
                  key = f.get("key") as
                    "types" | "grades" | "subjects" | "teachers",
                  value = String(f.get("value")).trim();
                if (!value || data[key].includes(value))
                  return E("Bitte einen neuen Namen eingeben.");
                save({ ...data, [key]: [...data[key], value] });
              }}
            >
              <label>
                Kategorie
                <select name="key">
                  <option value="subjects">Fach</option>
                  <option value="teachers">Professor/in</option>
                  <option value="types">Unterrichtsart</option>
                  <option value="grades">Stufe</option>
                </select>
              </label>
              <label>
                Name
                <input name="value" required maxLength={50} />
              </label>
              <button disabled={busy} className="gold">
                Hinzufügen
              </button>
            </form>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (lesson.end <= lesson.time)
                  return E("Das Ende muss nach dem Beginn liegen.");
                const list = [...lessons];
                list[idx < 0 ? list.length : idx] = lesson;
                save({ ...data, lessons: list });
              }}
            >
              <fieldset disabled={reader} className="fields">
                {(
                  [
                    "day",
                    "grade",
                    "time",
                    "end",
                    "subject",
                    "teacher",
                    "type",
                    "room",
                  ] as const
                ).map((k, i) => {
                  const list = [
                    days,
                    data.grades,
                    null,
                    null,
                    subs,
                    profs,
                    data.types,
                    null,
                  ][i];
                  return (
                    <label key={k}>
                      {
                        [
                          "Wochentag",
                          "Stufe",
                          "Beginn",
                          "Ende",
                          "Fach",
                          "Professor/in",
                          "Unterrichtsart",
                          "Raum",
                        ][i]
                      }
                      {list ? (
                        <select
                          value={lesson[k]}
                          onChange={(e) =>
                            L({
                              ...lesson,
                              [k]: i ? e.target.value : Number(e.target.value),
                            })
                          }
                        >
                          {list.map((v, j) => (
                            <option key={v} value={i ? v : j}>
                              {v}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <input
                          required
                          maxLength={45}
                          type={i === 7 ? "text" : "time"}
                          value={lesson[k]}
                          onChange={(e) =>
                            L({ ...lesson, [k]: e.target.value })
                          }
                        />
                      )}
                    </label>
                  );
                })}
              </fieldset>
              {!reader && (
                <>
                  <button
                    type="button"
                    onClick={() => open("Kategorien verwalten")}
                  >
                    <Plus />
                    Kategorien verwalten
                  </button>
                  <button disabled={busy} className="gold">
                    {account.admin ? "Speichern" : "Zugang prüfen"}
                  </button>
                </>
              )}
              {idx >= 0 && account.admin && (
                <button
                  disabled={busy}
                  type="button"
                  onClick={() => {
                    if (confirm("Unterricht wirklich löschen?"))
                      save({
                        ...data,
                        lessons: lessons.filter((_, i) => idx !== i),
                      });
                  }}
                >
                  Unterricht löschen
                </button>
              )}
            </form>
          )}
          {error && <p role="alert">{error}</p>}
        </section>
      </div>
    );
  }
}

createRoot(document.getElementById("root")!).render(<Page />);
