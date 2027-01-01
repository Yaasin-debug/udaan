// Home starter. Palette: indigo #1E2A78, saffron #FF9933, white space. Mobile-first, no heavy JS.
export default function Home() {
  return (
    <main style={{ fontFamily: "system-ui, 'Noto Sans', sans-serif" }}>
      <header style={{ background: "#1E2A78", color: "#fff", padding: "64px 24px" }}>
        <h1 style={{ fontSize: "2.5rem", maxWidth: 640 }}>Find a skill, an internship, a first step. Near you. Free.</h1>
        <form action="/opportunities" style={{ marginTop: 24, display: "flex", gap: 8, flexWrap: "wrap" }} role="search">
          <input name="q" aria-label="Search skill, state, district or pincode" placeholder="Skill, district or pincode" style={{ padding: 12, borderRadius: 8, minWidth: 260 }} />
          <button style={{ background: "#FF9933", padding: "12px 20px", borderRadius: 8, fontWeight: 700 }}>Search</button>
        </form>
        <p style={{ marginTop: 16 }}>Never pay money for a job. Genuine opportunities for youth are free.</p>
      </header>
    </main>
  );
}
