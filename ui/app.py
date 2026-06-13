import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from core.blockchain import Blockchain
from core.miner import Miner
from core.wallet import Wallet
from core.mempool import Mempool
from core.difficulty_adjuster import DifficultyAdjuster
from storage.persistence import PersistenceManager
from ui.styles import DARK_THEME_CSS, section_header, status_badge, hash_pill
from ui.dashboard import render_dashboard
from ui.explorer import render_explorer

st.set_page_config(
    page_title="PyChain",
    page_icon="⛓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)

PM = PersistenceManager("data")


def init_session_state():
    if "blockchain" not in st.session_state:
        saved = PM.load_blockchain()
        st.session_state.blockchain = saved
    if "wallets" not in st.session_state:
        loaded = PM.load_wallets()
        st.session_state.wallets = loaded if loaded else []
    if "miner_wallet" not in st.session_state:
        st.session_state.miner_wallet = None
    if "mempool" not in st.session_state:
        st.session_state.mempool = PM.load_mempool()


def save_state():
    if st.session_state.blockchain:
        PM.save_blockchain(st.session_state.blockchain)
    PM.save_mempool(st.session_state.mempool)
    all_wallets = list(st.session_state.wallets)
    mw = st.session_state.miner_wallet
    if mw and not any(w.address == mw.address for w in all_wallets):
        all_wallets.append(mw)
    if all_wallets:
        PM.save_wallets(all_wallets)


def _all_wallets():
    wallets = list(st.session_state.wallets)
    mw = st.session_state.miner_wallet
    if mw and not any(w.address == mw.address for w in wallets):
        wallets.append(mw)
    return wallets


def main():
    init_session_state()

    bc = st.session_state.blockchain
    mempool = st.session_state.mempool

    # ── Sidebar ──────────────────────────────────────────────
    with st.sidebar:
        st.markdown("""
        <div style="padding: 8px 0 24px 0;">
            <div style="
                font-family: 'Syne', sans-serif;
                font-size: 22px;
                font-weight: 800;
                color: #e8e8f0;
                letter-spacing: -0.02em;
            ">⛓ PyChain</div>
            <div style="
                font-family: 'Space Mono', monospace;
                font-size: 10px;
                color: #44445a;
                margin-top: 2px;
                text-transform: uppercase;
                letter-spacing: 0.1em;
            ">Blockchain educativa · v1.0</div>
        </div>
        """, unsafe_allow_html=True)

        page = st.radio(
            "nav",
            ["Dashboard", "Explorador"],
            label_visibility="collapsed",
        )

        st.markdown("<hr>", unsafe_allow_html=True)

        # Estado del sistema
        st.markdown("""
        <div style="
            font-family:'Space Mono',monospace;
            font-size:10px;
            color:#44445a;
            text-transform:uppercase;
            letter-spacing:0.1em;
            margin-bottom:12px;
        ">Estado del sistema</div>
        """, unsafe_allow_html=True)

        if bc:
            valid = bc.is_chain_valid()
            info = DifficultyAdjuster.get_adjustment_info(bc)
            avg_time = info.get("avg_block_time_seconds", 0.0)

            st.markdown(f"""
            <div style="display:flex;flex-direction:column;gap:8px;">
                <div style="background:#16161f;border:1px solid #2a2a3a;border-left:3px solid #00ff88;border-radius:8px;padding:12px 14px;">
                    <div style="color:#8888aa;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Altura</div>
                    <div style="color:#e8e8f0;font-size:22px;font-weight:700;font-family:'Space Mono',monospace;">{bc.height}</div>
                </div>
                <div style="background:#16161f;border:1px solid #2a2a3a;border-left:3px solid #4488ff;border-radius:8px;padding:12px 14px;">
                    <div style="color:#8888aa;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Dificultad PoW</div>
                    <div style="color:#e8e8f0;font-size:22px;font-weight:700;font-family:'Space Mono',monospace;">{bc.difficulty}</div>
                </div>
                <div style="background:#16161f;border:1px solid #2a2a3a;border-left:3px solid #ffaa00;border-radius:8px;padding:12px 14px;">
                    <div style="color:#8888aa;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Mempool</div>
                    <div style="color:#e8e8f0;font-size:22px;font-weight:700;font-family:'Space Mono',monospace;">{mempool.size()} <span style="font-size:11px;color:#8888aa;">txs</span></div>
                </div>
                <div style="background:#16161f;border:1px solid #2a2a3a;border-left:3px solid #8888aa;border-radius:8px;padding:12px 14px;">
                    <div style="color:#8888aa;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Tiempo/bloque</div>
                    <div style="color:#e8e8f0;font-size:22px;font-weight:700;font-family:'Space Mono',monospace;">{avg_time:.1f}<span style="font-size:11px;color:#8888aa;">s</span></div>
                </div>
            </div>
            <div style="margin-top:12px;">
                {status_badge("VÁLIDA" if valid else "INVÁLIDA", valid)}
            </div>
            """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            last = bc.last_block
            st.markdown(f"""
            <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;">
                <div style="margin-bottom:4px;">Último bloque</div>
                <div style="color:#00ff88;word-break:break-all;">{last.hash[:32]}...</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="
                background:#16161f;
                border:1px solid #ffaa0040;
                border-radius:8px;
                padding:14px;
                color:#ffaa00;
                font-family:'Space Mono',monospace;
                font-size:11px;
            ">⚠ Sin blockchain.<br>Crea wallets e inicializa.</div>
            """, unsafe_allow_html=True)

    # ── Main content ──────────────────────────────────────────
    if page == "Dashboard":
        render_dashboard(save_state)
    else:
        render_explorer()


if __name__ == "__main__":
    main()