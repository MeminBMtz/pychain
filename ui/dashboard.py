import streamlit as st
import os
from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction
from core.difficulty_adjuster import DifficultyAdjuster
from storage.report_exporter import ReportExporter
from ui.styles import section_header, hash_pill, tx_row, status_badge


def _all_wallets():
    wallets = list(st.session_state.wallets)
    mw = st.session_state.miner_wallet
    if mw and not any(w.address == mw.address for w in wallets):
        wallets.append(mw)
    return wallets

def _render_dashboard_content(save_callback):
    # ── Hero header ──────────────────────────────────────────
    bc = st.session_state.blockchain
    mempool = st.session_state.mempool
    wallets = _all_wallets()

    total_supply = sum(bc.get_balance(w.address) for w in wallets) if bc else 0
    total_txs = sum(len(b.transactions) for b in bc.chain) if bc else 0

    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, #16161f 0%, #1a1a28 100%);
        border: 1px solid #2a2a3a;
        border-radius: 16px;
        padding: 32px 36px;
        margin-bottom: 28px;
        position: relative;
        overflow: hidden;
    ">
        <div style="
            position:absolute;top:-40px;right:-40px;
            width:200px;height:200px;
            background: radial-gradient(circle, #00ff8812 0%, transparent 70%);
            border-radius:50%;
        "></div>
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;text-transform:uppercase;letter-spacing:0.15em;margin-bottom:8px;">
            PyChain · Nodo activo
        </div>
        <div style="font-family:'Syne',sans-serif;font-size:32px;font-weight:800;color:#e8e8f0;letter-spacing:-0.02em;margin-bottom:20px;">
            Dashboard de control
        </div>
        <div style="display:flex;gap:32px;flex-wrap:wrap;">
            <div>
                <div style="color:#44445a;font-size:10px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Bloques minados</div>
                <div style="color:#00ff88;font-size:28px;font-weight:700;font-family:'Space Mono',monospace;">{bc.height if bc else 0}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:10px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Supply circulante</div>
                <div style="color:#4488ff;font-size:28px;font-weight:700;font-family:'Space Mono',monospace;">{total_supply:.0f} <span style="font-size:13px;color:#8888aa;">coins</span></div>
            </div>
            <div>
                <div style="color:#44445a;font-size:10px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Transacciones totales</div>
                <div style="color:#ffaa00;font-size:28px;font-weight:700;font-family:'Space Mono',monospace;">{total_txs}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:10px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Wallets</div>
                <div style="color:#e8e8f0;font-size:28px;font-weight:700;font-family:'Space Mono',monospace;">{len(wallets)}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([1, 1], gap="large")
    with col_left:
        _render_wallets_section(save_callback)
    with col_right:
        _render_mining_section(save_callback)

    st.markdown("<hr>", unsafe_allow_html=True)
    _render_send_transaction_section(save_callback)
    st.markdown("<hr>", unsafe_allow_html=True)
    _render_mempool_section(save_callback)
    st.markdown("<hr>", unsafe_allow_html=True)
    _render_export_section()


def _render_guide_panel():
    bc = st.session_state.blockchain
    wallets = _all_wallets()
    mempool = st.session_state.mempool

    step = 0
    if len(wallets) >= 1:
        step = 1
    if bc is not None:
        step = 2
    if bc is not None and mempool.size() > 0:
        step = 3
    if bc is not None and bc.height > 1:
        step = 4

    steps = [
        {
            "num": 1,
            "title": "Crear wallets",
            "concept": "Criptografía de clave pública · ECDSA · secp256k1",
            "desc": "Genera un par de claves asimétricas: la clave privada firma transacciones y nunca se comparte; la clave pública deriva tu dirección SHA-256 visible en la red.",
            "done": len(wallets) >= 1,
            "active": len(wallets) == 0,
        },
        {
            "num": 2,
            "title": "Inicializar blockchain",
            "concept": "Bloque génesis · Hash SHA-256 · Coinbase",
            "desc": "El bloque #0 es el origen absoluto de la cadena: contiene una transacción coinbase que acuña coins nuevos y establece el previous_hash como 64 ceros por convención.",
            "done": bc is not None,
            "active": len(wallets) >= 1 and bc is None,
        },
        {
            "num": 3,
            "title": "Crear transacción",
            "concept": "Modelo UTXO · Firma digital · Mempool",
            "desc": "En lugar de balances, el sistema rastrea outputs no gastados (UTXOs); tu clave privada firma la TX con ECDSA y entra a la mempool hasta ser confirmada en un bloque.",
            "done": bc is not None and bc.height > 1,
            "active": bc is not None and mempool.size() == 0 and bc.height == 1,
        },
        {
            "num": 4,
            "title": "Minar bloque",
            "concept": "Proof of Work · Nonce · Dificultad",
            "desc": "El minero varía el nonce hasta que el double-SHA256 del header empiece con N ceros (dificultad); encontrarlo requiere fuerza bruta — verificarlo es instantáneo.",
            "done": bc is not None and bc.height > 1,
            "active": bc is not None and mempool.size() > 0,
        },
        {
            "num": 5,
            "title": "Explorar y validar",
            "concept": "Inmutabilidad · Encadenamiento · Integridad",
            "desc": "Cada bloque contiene el hash del anterior; alterar un bloque histórico cambia su hash, rompe el enlace con el siguiente y la cadena queda inválida — esto es la inmutabilidad.",
            "done": False,
            "active": bc is not None and bc.height > 1,
        },
    ]

    st.markdown("""
    <div style="font-family:'Space Mono',monospace;font-size:9px;color:#44445a;
    text-transform:uppercase;letter-spacing:0.15em;margin-bottom:20px;">
        PyChain · Guía académica paso a paso
    </div>
    """, unsafe_allow_html=True)

    for s in steps:
        if s["done"]:
            accent = "#00ff88"
            bg = "#00ff8808"
            border = "#00ff8830"
            num_bg = "#00ff8820"
            symbol = "✓"
            tag_color = "#00ff88"
            desc_color = "#8888aa"
            title_color = "#00ff88"
        elif s["active"]:
            accent = "#4488ff"
            bg = "#4488ff08"
            border = "#4488ff40"
            num_bg = "#4488ff20"
            symbol = str(s["num"])
            tag_color = "#4488ff"
            desc_color = "#aaaacc"
            title_color = "#e8e8f0"
        else:
            accent = "#2a2a3a"
            bg = "#0a0a0f"
            border = "#1e1e2a"
            num_bg = "#16161f"
            symbol = str(s["num"])
            tag_color = "#44445a"
            desc_color = "#2a2a3a"
            title_color = "#44445a"

        status_text = "COMPLETADO" if s["done"] else ("EN CURSO" if s["active"] else "PENDIENTE")

        st.markdown(f"""
        <div style="
            background:{bg};
            border:1px solid {border};
            border-left:3px solid {accent};
            border-radius:12px;
            padding:20px 22px;
            margin-bottom:10px;
        ">
            <div style="display:flex;align-items:center;gap:14px;margin-bottom:12px;">
                <div style="
                    min-width:32px;height:32px;
                    background:{num_bg};
                    border:1px solid {accent}44;
                    border-radius:50%;
                    display:flex;align-items:center;justify-content:center;
                    font-family:'Space Mono',monospace;
                    font-size:12px;font-weight:700;
                    color:{accent};
                    flex-shrink:0;
                ">{symbol}</div>
                <div style="flex:1;">
                    <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                        <div style="font-family:'Syne',sans-serif;font-size:15px;font-weight:700;color:{title_color};">
                            {s["title"]}
                        </div>
                        <span style="
                            background:{accent}18;
                            border:1px solid {accent}33;
                            color:{tag_color};
                            font-family:'Space Mono',monospace;
                            font-size:8px;font-weight:700;
                            padding:2px 7px;border-radius:3px;
                            text-transform:uppercase;letter-spacing:0.1em;
                        ">{status_text}</span>
                    </div>
                    <div style="
                        font-family:'Space Mono',monospace;
                        font-size:9px;color:{accent}99;
                        margin-top:2px;letter-spacing:0.04em;
                    ">{s["concept"]}</div>
                </div>
            </div>
            <div style="
                font-family:'Space Mono',monospace;
                font-size:11px;
                color:{desc_color};
                line-height:1.7;
                padding-left:46px;
            ">{s["desc"]}</div>
        </div>
        """, unsafe_allow_html=True)

    # Glosario al fondo
    st.markdown("""
    <div style="
        background:#0a0a0f;
        border:1px solid #1e1e2a;
        border-radius:12px;
        padding:20px 22px;
        margin-top:10px;
    ">
        <div style="font-family:'Space Mono',monospace;font-size:9px;color:#44445a;
        text-transform:uppercase;letter-spacing:0.15em;margin-bottom:14px;">
            Glosario rápido
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px 24px;">
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">UTXO</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Output no gastado; unidad de saldo.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">Hash</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Huella digital determinista de datos.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">PoW</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Puzzle computacional para validar bloques.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">Nonce</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Número que el minero varía hasta cumplir PoW.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">ECDSA</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Algoritmo de firma sobre curva elíptica.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">Mempool</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Cola de TXs pendientes de confirmación.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">Coinbase</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— TX especial que acuña la recompensa del minero.</span></div>
            <div><span style="color:#4488ff;font-family:'Space Mono',monospace;font-size:10px;font-weight:700;">Merkle</span> <span style="color:#44445a;font-family:'Space Mono',monospace;font-size:10px;">— Árbol de hashes que resume todas las TXs.</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_dashboard(save_callback):
    tab_dash, tab_guide = st.tabs(["⚙  Dashboard", "📖  Guía de uso"])

    with tab_dash:
        _render_dashboard_content(save_callback)

    with tab_guide:
        _render_guide_panel()


def _render_wallets_section(save_callback):
    st.markdown(section_header(
        "Wallets",
        "Identidades criptográficas ECDSA secp256k1",
        "#00ff88"
    ), unsafe_allow_html=True)

    with st.container():
        col_input, col_btn = st.columns([3, 1])
        with col_input:
            label = st.text_input("Nombre", value="Alice", label_visibility="collapsed",
                                  placeholder="Nombre de la wallet")
        with col_btn:
            create = st.button("+ Crear", use_container_width=True)

    if create:
        wallet = Wallet.create(label)
        st.session_state.wallets.append(wallet)
        save_callback()
        st.success(f"Wallet '{label}' creada exitosamente.")

    bc = st.session_state.blockchain
    wallets = _all_wallets()

    if not wallets:
        st.markdown("""
        <div style="
            background:#16161f;border:1px dashed #2a2a3a;
            border-radius:10px;padding:24px;text-align:center;
            color:#44445a;font-family:'Space Mono',monospace;font-size:12px;
        ">
            Sin wallets.<br>Crea una para comenzar.
        </div>
        """, unsafe_allow_html=True)
        return

    mw = st.session_state.miner_wallet
    for w in wallets:
        balance = bc.get_balance(w.address) if bc else 0.0
        is_miner = mw and w.address == mw.address
        accent = "#ffaa00" if is_miner else "#4488ff"
        role_label = "MINERO" if is_miner else "USUARIO"
        role_color = "#ffaa00" if is_miner else "#4488ff"

        st.markdown(f"""
        <div style="
            background:#16161f;
            border:1px solid #2a2a3a;
            border-left:3px solid {accent};
            border-radius:10px;
            padding:16px 18px;
            margin-bottom:8px;
        ">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">
                <div>
                    <span style="font-family:'Syne',sans-serif;font-size:15px;font-weight:700;color:#e8e8f0;">{w.label}</span>
                    <span style="
                        background:{role_color}18;
                        border:1px solid {role_color}44;
                        color:{role_color};
                        font-family:'Space Mono',monospace;
                        font-size:9px;
                        font-weight:700;
                        padding:2px 7px;
                        border-radius:4px;
                        margin-left:8px;
                        text-transform:uppercase;
                        letter-spacing:0.08em;
                    ">{role_label}</span>
                </div>
                <div style="text-align:right;">
                    <div style="color:{accent};font-family:'Space Mono',monospace;font-size:20px;font-weight:700;">{balance:.2f}</div>
                    <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;">coins</div>
                </div>
            </div>
            <div style="font-family:'Space Mono',monospace;font-size:9px;color:#44445a;word-break:break-all;line-height:1.6;">
                <span style="color:#8888aa;">ADDR</span> {w.address[:32]}...
            </div>
        </div>
        """, unsafe_allow_html=True)


def _render_mining_section(save_callback):
    st.markdown(section_header(
        "Minería",
        "Proof of Work · SHA-256 · Ajuste dinámico",
        "#ffaa00"
    ), unsafe_allow_html=True)

    bc = st.session_state.blockchain
    wallets = st.session_state.wallets
    mempool = st.session_state.mempool

    if not wallets:
        st.markdown("""
        <div style="background:#16161f;border:1px dashed #2a2a3a;border-radius:10px;
        padding:24px;text-align:center;color:#44445a;font-family:'Space Mono',monospace;font-size:12px;">
            Crea al menos una wallet para minar.
        </div>
        """, unsafe_allow_html=True)
        return

    selected_label = st.selectbox("Wallet del minero", [w.label for w in wallets],
                                  label_visibility="collapsed")
    selected_wallet = next(w for w in wallets if w.label == selected_label)

    if bc is None:
        st.button(
            "⚡ Inicializar blockchain (Génesis)",
            use_container_width=True,
            key="init_bc"
        )
        if st.session_state.get("init_bc"):
            bc = Blockchain.create(selected_wallet)
            st.session_state.blockchain = bc
            st.session_state.miner_wallet = selected_wallet
            save_callback()
            st.success(f"Bloque génesis creado. {selected_wallet.label} recibió 50 coins.")
            st.rerun()
        return

    # Info de dificultad
    info = DifficultyAdjuster.get_adjustment_info(bc)
    next_adj = info["blocks_until_adjustment"]
    avg_t = info.get("avg_block_time_seconds", 0.0)
    target = DifficultyAdjuster.TARGET_TIME_SECONDS

    diff_pct = min(int((avg_t / target) * 100), 100) if target > 0 else 0

    st.markdown(f"""
    <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:18px;margin-bottom:14px;">
        <div style="display:flex;justify-content:space-between;margin-bottom:14px;">
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Dificultad actual</div>
                <div style="color:#ffaa00;font-size:26px;font-weight:700;font-family:'Space Mono',monospace;">{"0" * bc.difficulty}<span style="color:#44445a;">...</span></div>
            </div>
            <div style="text-align:right;">
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Ajuste en</div>
                <div style="color:#e8e8f0;font-size:26px;font-weight:700;font-family:'Space Mono',monospace;">{next_adj} <span style="font-size:12px;color:#8888aa;">bloques</span></div>
            </div>
        </div>
        <div style="background:#0a0a0f;border-radius:6px;height:6px;overflow:hidden;">
            <div style="height:100%;width:{diff_pct}%;background:linear-gradient(90deg,#ffaa00,#ff6600);border-radius:6px;transition:width 0.3s;"></div>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:6px;">
            <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;">t̄ = {avg_t:.1f}s por bloque</div>
            <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;">objetivo = {target:.0f}s</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pending = mempool.get_transactions(strategy="fee")
    fees_total = mempool.total_fees()
    reward = bc.mining_reward + fees_total

    st.markdown(f"""
    <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:16px 18px;margin-bottom:14px;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Txs en mempool</div>
                <div style="color:#e8e8f0;font-size:20px;font-weight:700;font-family:'Space Mono',monospace;">{mempool.size()}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Fees totales</div>
                <div style="color:#ffaa00;font-size:20px;font-weight:700;font-family:'Space Mono',monospace;">{fees_total:.2f}</div>
            </div>
            <div style="text-align:right;">
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Recompensa total</div>
                <div style="color:#00ff88;font-size:20px;font-weight:700;font-family:'Space Mono',monospace;">{reward:.2f}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    miner_wallet = st.session_state.miner_wallet or selected_wallet
    if st.button("⛏ Minar bloque", type="primary", use_container_width=True):
        miner = Miner(miner_wallet)
        with st.spinner(f"Ejecutando PoW · dificultad {bc.difficulty} · buscando hash con {'0' * bc.difficulty}..."):
            block = miner.mine_block(bc, pending)
            bc.add_block(block)
            mempool.remove_confirmed(block)
            save_callback()

        new_info = DifficultyAdjuster.get_adjustment_info(bc)
        st.success(
            f"Bloque #{block.header.index} minado · "
            f"nonce: {block.header.nonce:,} · "
            f"hash: {block.hash[:20]}..."
        )
        if info["current_difficulty"] != new_info["current_difficulty"]:
            st.info(
                f"Dificultad ajustada: "
                f"{info['current_difficulty']} → {new_info['current_difficulty']}"
            )
        st.rerun()


def _render_send_transaction_section(save_callback):
    st.markdown(section_header(
        "Nueva transacción",
        "Firmada con ECDSA · validada contra UTXOSet · entra a mempool",
        "#4488ff"
    ), unsafe_allow_html=True)

    bc = st.session_state.blockchain
    if bc is None:
        st.markdown("""
        <div style="background:#16161f;border:1px dashed #2a2a3a;border-radius:10px;
        padding:20px;text-align:center;color:#44445a;font-family:'Space Mono',monospace;font-size:12px;">
            Inicializa la blockchain primero.
        </div>
        """, unsafe_allow_html=True)
        return

    all_wallets = _all_wallets()
    if len(all_wallets) < 2:
        st.markdown("""
        <div style="background:#16161f;border:1px dashed #2a2a3a;border-radius:10px;
        padding:20px;text-align:center;color:#44445a;font-family:'Space Mono',monospace;font-size:12px;">
            Necesitas al menos 2 wallets para enviar.
        </div>
        """, unsafe_allow_html=True)
        return

    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])

    with col1:
        sender_label = st.selectbox("Emisor", [w.label for w in all_wallets], key="tx_sender")
        sender = next(w for w in all_wallets if w.label == sender_label)
        balance = bc.get_balance(sender.address)
        st.markdown(f"""
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#8888aa;margin-top:2px;">
            Balance: <span style="color:#00ff88;">{balance:.2f} coins</span>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        recipients = [w for w in all_wallets if w.label != sender_label]
        if not recipients:
            st.info("Necesitas otra wallet como receptor.")
            return
        recipient_label = st.selectbox("Receptor", [w.label for w in recipients], key="tx_recipient")
        recipient = next(w for w in recipients if w.label == recipient_label)
        rec_balance = bc.get_balance(recipient.address)
        st.markdown(f"""
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#8888aa;margin-top:2px;">
            Balance: <span style="color:#4488ff;">{rec_balance:.2f} coins</span>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        amount = st.number_input("Cantidad", min_value=0.1, value=10.0, step=0.1)

    with col4:
        fee = st.number_input("Fee", min_value=0.0, value=1.0, step=0.1)

    # Preview de la transacción
    change = balance - amount - fee
    valid_preview = change >= 0
    change_color = "#00ff88" if valid_preview else "#ff4466"

    st.markdown(f"""
    <div style="
        background:#16161f;border:1px solid #2a2a3a;border-radius:10px;
        padding:16px 20px;margin:14px 0;
        display:flex;gap:32px;align-items:center;flex-wrap:wrap;
    ">
        <div>
            <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Enviando</div>
            <div style="color:#e8e8f0;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{amount:.2f} <span style="color:#44445a;font-size:11px;">coins</span></div>
        </div>
        <div style="color:#44445a;font-size:20px;">→</div>
        <div>
            <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Fee minero</div>
            <div style="color:#ffaa00;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{fee:.2f}</div>
        </div>
        <div style="color:#44445a;font-size:20px;">+</div>
        <div>
            <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Cambio a {sender.label}</div>
            <div style="color:{change_color};font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{max(change,0):.2f}</div>
        </div>
        <div style="margin-left:auto;">
            {'<span style="color:#00ff88;font-family:\'Space Mono\',monospace;font-size:11px;">✓ Fondos suficientes</span>' if valid_preview else '<span style="color:#ff4466;font-family:\'Space Mono\',monospace;font-size:11px;">✗ Fondos insuficientes</span>'}
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("→ Firmar y enviar a mempool", use_container_width=True,
                 disabled=not valid_preview):
        try:
            tx = Transaction.create(
                sender_wallet=sender,
                recipient_address=recipient.address,
                amount=amount,
                fee=fee,
                utxo_set=bc.utxo_set,
            )
            result = st.session_state.mempool.add_transaction(tx, bc.utxo_set)
            if result.is_valid:
                save_callback()
                st.success(
                    f"TX firmada con ECDSA · en mempool · "
                    f"ID: {tx.tx_id[:20]}..."
                )
            else:
                for err in result.errors:
                    st.error(f"Validación: {err}")
        except ValueError as e:
            st.error(f"Error: {e}")


def _render_mempool_section(save_callback):
    mempool = st.session_state.mempool
    bc = st.session_state.blockchain

    st.markdown(section_header(
        f"Mempool  ·  {mempool.size()} pendientes",
        f"Fees totales: {mempool.total_fees():.2f} coins · ordenar por:",
        "#8888aa"
    ), unsafe_allow_html=True)

    if mempool.size() == 0:
        st.markdown("""
        <div style="
            background:#16161f;border:1px dashed #2a2a3a;
            border-radius:10px;padding:28px;text-align:center;
        ">
            <div style="color:#44445a;font-family:'Space Mono',monospace;font-size:12px;margin-bottom:6px;">
                Mempool vacía
            </div>
            <div style="color:#2a2a3a;font-family:'Space Mono',monospace;font-size:10px;">
                Las transacciones confirmadas se eliminan automáticamente
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    col_strat, _ = st.columns([1, 3])
    with col_strat:
        strategy = st.radio("Orden", ["fee", "fifo"], horizontal=True,
                            label_visibility="collapsed")

    txs = mempool.get_transactions(max_count=20, strategy=strategy)
    all_wallets = _all_wallets()
    addr_to_label = {w.address: w.label for w in all_wallets}

    for tx in txs:
        sender_name = addr_to_label.get(tx.sender_address, tx.sender_address[:12] + "...")
        for out in tx.outputs:
            if out.address != tx.sender_address:
                recip_name = addr_to_label.get(out.address, out.address[:12] + "...")
                st.markdown(
                    tx_row(sender_name, recip_name, out.amount, tx.fee, tx.tx_id),
                    unsafe_allow_html=True
                )

        col_del, col_space = st.columns([1, 5])
        with col_del:
            if st.button("Eliminar", key=f"del_{tx.tx_id}",
                         help="Eliminar de la mempool"):
                mempool.remove_transaction(tx.tx_id)
                save_callback()
                st.rerun()


def _render_export_section():
    bc = st.session_state.blockchain
    if bc is None:
        return

    st.markdown(section_header(
        "Exportar reporte",
        "Snapshot completo del estado de la blockchain",
        "#00ff88"
    ), unsafe_allow_html=True)

    wallets = _all_wallets()
    exporter = ReportExporter("data")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:18px;margin-bottom:10px;">
            <div style="color:#e8e8f0;font-family:'Syne',sans-serif;font-weight:700;margin-bottom:6px;">JSON estructurado</div>
            <div style="color:#8888aa;font-family:'Space Mono',monospace;font-size:10px;line-height:1.7;">
                · Todos los bloques y transacciones<br>
                · Balances por wallet<br>
                · Estadísticas de minado<br>
                · Legible por máquina
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Exportar JSON", use_container_width=True):
            path = exporter.export_json(bc, wallets)
            with open(path, "rb") as f:
                st.download_button(
                    "⬇ Descargar JSON",
                    f,
                    file_name=os.path.basename(path),
                    mime="application/json",
                    use_container_width=True,
                )

    with col2:
        st.markdown("""
        <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:18px;margin-bottom:10px;">
            <div style="color:#e8e8f0;font-family:'Syne',sans-serif;font-weight:700;margin-bottom:6px;">PDF para entrega</div>
            <div style="color:#8888aa;font-family:'Space Mono',monospace;font-size:10px;line-height:1.7;">
                · Resumen ejecutivo<br>
                · Tabla de balances<br>
                · Historial de bloques<br>
                · Listo para imprimir
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Exportar PDF", use_container_width=True):
            path = exporter.export_pdf(bc, wallets)
            with open(path, "rb") as f:
                st.download_button(
                    "⬇ Descargar PDF",
                    f,
                    file_name=os.path.basename(path),
                    mime="application/pdf",
                    use_container_width=True,
                )