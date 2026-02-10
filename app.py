import streamlit as st
import json
import db
from llm import recap_session, build_encounter

st.set_page_config(
    page_title="D&D 5e (2024) DM Agent — OpenAI",
    layout="wide"
)

if "app_paused" not in st.session_state:
    st.session_state.app_paused = False

db.init_db()

st.title("🐉 D&D 5e (2024) AI DM Agent" + (" — PAUSED" if st.session_state.get("app_paused", False) else ""))


# ----- Pause / Resume (prevents any actions while paused) -----
if "app_paused" not in st.session_state:
    st.session_state.app_paused = False

with st.sidebar:
    st.markdown("---")
    st.subheader("App Control")

    if st.session_state.app_paused:
        st.warning("Paused: no actions will run.")
        if st.button("▶ Resume App"):
            st.session_state.app_paused = False
            st.rerun()
    else:
        st.success("Running")
        if st.button("⏸ Pause App"):
            st.session_state.app_paused = True
            st.rerun()

# ----- Sidebar: Campaign Selection -----
campaigns = db.list_campaigns()
campaign_names = [c[1] for c in campaigns]

with st.sidebar:
    st.header("Campaigns")

    new_campaign = st.text_input("New campaign name")
    if st.button("Create Campaign") and new_campaign.strip():
        db.create_campaign(new_campaign.strip())
        st.rerun()

    if not campaign_names:
        st.info("Create a campaign to begin.")
        st.stop()

    selected = st.selectbox("Select campaign", campaign_names)
    campaign_id = next(c[0] for c in campaigns if c[1] == selected)

memory = db.load_memory(campaign_id)

# If paused, show an idle screen and stop execution before any buttons can run.
if st.session_state.app_paused:
    st.info("App is paused. Click **Resume App** in the sidebar to continue.")
    st.stop()


def memory_digest(memory: dict, limit_each: int = 8) -> str:
    def top(d):
        return list(d.keys())[:limit_each] if isinstance(d, dict) else []
    npcs = top(memory.get("npc", {}))
    locs = top(memory.get("location", {}))
    threads = top(memory.get("thread", {}))
    items = top(memory.get("item", {}))
    return (
        f"Known NPCs: {', '.join(npcs) or 'None'}\n"
        f"Known Locations: {', '.join(locs) or 'None'}\n"
        f"Known Threads: {', '.join(threads) or 'None'}\n"
        f"Known Items: {', '.join(items) or 'None'}\n"
    )


tabs = st.tabs(["📝 Recap", "📜 Session History", "⚔️ Encounter Builder", "💸 Cost Dashboard"])


# ----- TAB 1: RECAP -----
with tabs[0]:
    st.subheader("Session Recap & Memory Update")
    notes = st.text_area("Paste session notes", height=220)
    run_guardrail = st.checkbox("Run consistency check", value=False)

    if st.button("Generate Recap") and notes.strip():
        digest = memory_digest(memory)
        recap, usage = recap_session(notes, digest, model="gpt-4o-mini")

        db.log_usage(
            campaign_id=campaign_id,
            kind="recap",
            model=usage.get("model", "unknown"),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            total_tokens=usage.get("total_tokens"),
            cost_usd=usage.get("cost_usd_est"),
            meta={"feature": "recap"},
        )

        cost = usage.get("cost_usd_est")
        st.caption(
            f"Tokens: in={usage.get('input_tokens')} out={usage.get('output_tokens')} | "
            f"Est cost=${cost:.6f}" if isinstance(cost, (int, float)) else
            f"Tokens: in={usage.get('input_tokens')} out={usage.get('output_tokens')} | Est cost=unknown"
        )

     

        st.markdown("### Summary")
        st.write(recap["session_summary"])

        for npc in recap["npcs_added"]:
            db.upsert_memory_item(campaign_id, "npc", npc["name"], npc)

        for loc in recap["locations_added"]:
            db.upsert_memory_item(campaign_id, "location", loc["name"], loc)

        for thread in recap["threads_added"]:
            db.upsert_memory_item(campaign_id, "thread", thread["thread"], thread)

        for loot in recap["loot_updates"]:
            db.upsert_memory_item(campaign_id, "item", loot["item"], loot)

        db.save_session(campaign_id, notes, recap)
        st.success("Session saved & memory updated!")
        st.rerun()

# ----- TAB 2: SESSION HISTORY -----
with tabs[1]:
    st.subheader("Past Sessions")
    sessions = db.list_sessions(campaign_id)

    if not sessions:
        st.info("No sessions yet.")
    else:
        for created_at, recap_json in sessions:
            with st.expander(created_at):
                parsed = json.loads(recap_json)
                st.markdown("**Summary**")
                st.write(parsed.get("session_summary", ""))
                st.markdown("**Full Recap JSON**")
                st.json(parsed)

# ----- TAB 3: ENCOUNTER BUILDER -----
with tabs[2]:
    st.subheader("Encounter Builder")

    col1, col2 = st.columns(2)
    with col1:
        party_size = st.number_input("Party size", 1, 8, 4)
        party_level = st.number_input("Party level", 1, 20, 5)
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard", "Deadly"])

    with col2:
        environment = st.text_input("Environment", "ancient ruins")
        vibe = st.text_input("Vibe / themes", "undead, tense")

    run_guardrail2 = st.checkbox("Run consistency check on encounter", value=False)

    if st.button("Generate Encounter"):
        digest = memory_digest(memory, limit_each=5)

        payload = {
            "party_size": party_size,
            "party_level": party_level,
            "difficulty": difficulty,
            "environment": environment,
            "vibe": vibe,
            "memory_digest": digest
        }

        try:
            encounter, usage = build_encounter(payload, model="gpt-4o")

            db.log_usage(
                campaign_id=campaign_id,
                kind="encounter",
                model=usage.get("model", "unknown"),
                input_tokens=usage.get("input_tokens"),
                output_tokens=usage.get("output_tokens"),
                total_tokens=usage.get("total_tokens"),
                cost_usd=usage.get("cost_usd_est"),
                meta={"feature": "encounter"},
            )

            cost = usage.get("cost_usd_est")
            st.caption(
                f"Tokens: in={usage.get('input_tokens')} out={usage.get('output_tokens')} | "
                f"Est cost=${cost:.6f}" if isinstance(cost, (int, float)) else
                f"Tokens: in={usage.get('input_tokens')} out={usage.get('output_tokens')} | Est cost=unknown"
            )

        except Exception as e:
            st.error(f"OpenAI API error: {e}")
            st.stop()

        # (Optional) Consistency check — costs an extra call, keep it off by default
        # if run_guardrail2:
        #     encounter = consistency_check(encounter, memory)

        st.markdown("### Encounter Pitch")
        st.write(encounter["encounter_pitch"])

        st.markdown("### Enemy Roles")
        for r in encounter["enemy_roles"]:
            st.write(f"- **{r['count']}× {r['role'].title()}** — {r['example']}")

        st.markdown("### Terrain Features")
        for t in encounter["terrain_features"]:
            st.write(f"- {t}")

        st.markdown("### Tactics")
        for t in encounter["tactics"]:
            st.write(f"- {t}")

        st.markdown("### Difficulty Knobs")
        st.json(encounter["dial_knobs"])


# ----- TAB 4: COST DASHBOARD -----
with tabs[3]:
    st.subheader("Cost Dashboard (Estimates)")

    rows = db.list_usage(campaign_id=campaign_id, limit=200)

    if not rows:
        st.info("No usage logged yet. Generate a recap or encounter first.")
    else:
        total_cost = sum((r[6] or 0.0) for r in rows)
        total_tokens = sum((r[5] or 0) for r in rows)

        c1, c2 = st.columns(2)
        c1.metric("Total est. cost (last 200 calls)", f"${total_cost:,.4f}")
        c2.metric("Total tokens (last 200 calls)", f"{total_tokens:,}")

        st.markdown("### Recent calls")
        st.dataframe(
            [
                {
                    "time": r[0],
                    "kind": r[1],
                    "model": r[2],
                    "input_tokens": r[3],
                    "output_tokens": r[4],
                    "total_tokens": r[5],
                    "est_cost_usd": r[6],
                }
                for r in rows
            ],
            use_container_width=True,
        )

        st.caption("Pricing used: gpt-4o ($2.50 in / $10 out per 1M), gpt-4o-mini ($0.15 in / $0.60 out per 1M).")

