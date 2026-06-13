import streamlit as st
import plotly.graph_objects as go
from core.validator import BlockValidator
from ui.styles import section_header, hash_pill, status_badge


def _all_wallets():
    wallets = list(st.session_state.wallets)
    mw = st.session_state.miner_wallet
    if mw and not any(w.address == mw.address for w in wallets):
        wallets.append(mw)
    return wallets


def render_explorer():
    bc = st.session_state.blockchain

    st.markdown(f"""
    <div style="
        background:linear-gradient(135deg,#16161f 0%,#1a1a28 100%);
        border:1px solid #2a2a3a;border-radius:16px;
        padding:28px 36px;margin-bottom:28px;
        position:relative;overflow:hidden;
    ">
        <div style="position:absolute;top:-40px;right:-40px;width:200px;height:200px;
        background:radial-gradient(circle,#4488ff12 0%,transparent 70%);border-radius:50%;"></div>
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;text-transform:uppercase;letter-spacing:0.15em;margin-bottom:6px;">
            PyChain · Explorador
        </div>
        <div style="font-family:'Syne',sans-serif;font-size:30px;font-weight:800;color:#e8e8f0;letter-spacing:-0.02em;">
            Blockchain Explorer
        </div>
    </div>
    """, unsafe_allow_html=True)

    if bc is None:
        st.markdown("""
        <div style="background:#16161f;border:1px solid #ffaa0030;border-radius:12px;
        padding:32px;text-align:center;">
            <div style="color:#ffaa00;font-family:'Space Mono',monospace;font-size:13px;margin-bottom:8px;">
                ⚠ Sin blockchain activa
            </div>
            <div style="color:#44445a;font-family:'Space Mono',monospace;font-size:11px;">
                Ve al Dashboard para crear wallets e inicializar.
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    tab1, tab2, tab3, tab4 = st.tabs([
        "⛓  Cadena",
        "🧱  Bloques",
        "🔍  Direcciones",
        "✓  Validación",
    ])

    with tab1:
        _render_chain_visualization(bc)
    with tab2:
        _render_block_detail(bc)
    with tab3:
        _render_address_lookup(bc)
    with tab4:
        _render_validation_panel(bc)


def _render_chain_visualization(bc):
    st.markdown(section_header(
        "Cadena de bloques",
        "Cada bloque encadena el hash del anterior — inmutabilidad garantizada",
        "#4488ff"
    ), unsafe_allow_html=True)

    chain = bc.chain
    if not chain:
        return

    # Gráfico de bloques
    fig = go.Figure()

    for i, block in enumerate(chain):
        x = i * 2.4
        is_genesis = i == 0
        color_fill = "#1D4B30" if is_genesis else "#1a2440"
        color_border = "#00ff88" if is_genesis else "#4488ff"
        label = "GÉNESIS" if is_genesis else f"#{block.header.index}"

        fig.add_shape(
            type="rect",
            x0=x - 0.9, y0=0.1, x1=x + 0.9, y1=0.9,
            fillcolor=color_fill,
            line=dict(color=color_border, width=1.5),
        )

        fig.add_annotation(
            x=x, y=0.78,
            text=f"<b>{label}</b>",
            showarrow=False,
            font=dict(color=color_border, size=12, family="Space Mono"),
        )
        fig.add_annotation(
            x=x, y=0.58,
            text=f"{len(block.transactions)} txs",
            showarrow=False,
            font=dict(color="#8888aa", size=10, family="Space Mono"),
        )
        fig.add_annotation(
            x=x, y=0.40,
            text=f"n:{block.header.nonce:,}",
            showarrow=False,
            font=dict(color="#44445a", size=9, family="Space Mono"),
        )
        fig.add_annotation(
            x=x, y=0.23,
            text=block.hash[:10] + "...",
            showarrow=False,
            font=dict(color="#44445a", size=8, family="Space Mono"),
        )

        if i > 0:
            fig.add_shape(
                type="line",
                x0=x - 1.6, y0=0.5,
                x1=x - 0.92, y1=0.5,
                line=dict(color="#2a2a3a", width=1.5),
            )
            fig.add_annotation(
                x=x - 1.25, y=0.5,
                ax=x - 0.95, ay=0.5,
                xref="x", yref="y", axref="x", ayref="y",
                showarrow=True, arrowhead=2,
                arrowcolor="#4488ff", arrowwidth=1.5,
            )

    total_w = max(len(chain) * 2.4, 4)
    fig.update_layout(
        xaxis=dict(range=[-1.2, total_w - 1.2], showgrid=False,
                   zeroline=False, showticklabels=False),
        yaxis=dict(range=[0, 1], showgrid=False,
                   zeroline=False, showticklabels=False),
        height=180,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

    valid = bc.is_chain_valid()
    col1, col2, col3 = st.columns(3)
    col1.markdown(
        f'<div style="text-align:center">{status_badge("VÁLIDA" if valid else "INVÁLIDA", valid)}</div>',
        unsafe_allow_html=True
    )
    col2.markdown(
        f'<div style="text-align:center;font-family:\'Space Mono\',monospace;font-size:12px;color:#8888aa;">{bc.height} bloques encadenados</div>',
        unsafe_allow_html=True
    )
    col3.markdown(
        f'<div style="text-align:center;font-family:\'Space Mono\',monospace;font-size:12px;color:#8888aa;">dificultad actual: {bc.difficulty}</div>',
        unsafe_allow_html=True
    )

    # Timeline de bloques con métricas
    st.markdown(section_header("Timeline", "", "#2a2a3a"), unsafe_allow_html=True)

    if len(chain) >= 2:
        block_nums = [f"#{b.header.index}" for b in chain[1:]]
        times = [
            chain[i].header.timestamp - chain[i-1].header.timestamp
            for i in range(1, len(chain))
        ]
        nonces = [b.header.nonce for b in chain[1:]]

        fig2 = go.Figure()
        fig2.add_trace(go.Bar(
            x=block_nums, y=times,
            marker_color="#4488ff",
            marker_opacity=0.8,
            name="Tiempo (s)",
        ))
        fig2.update_layout(
            height=200,
            margin=dict(l=0, r=0, t=10, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#8888aa", family="Space Mono", size=10),
            xaxis=dict(gridcolor="#1e1e2a", showgrid=False),
            yaxis=dict(gridcolor="#1e1e2a", title="segundos"),
            showlegend=False,
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.markdown("""
        <div style="color:#44445a;font-family:'Space Mono',monospace;font-size:11px;text-align:center;padding:20px;">
            Mina más bloques para ver el timeline de tiempos.
        </div>
        """, unsafe_allow_html=True)


def _render_block_detail(bc):
    st.markdown(section_header(
        "Detalle de bloque",
        "Inspecciona cada bloque: header, transacciones, hashes",
        "#4488ff"
    ), unsafe_allow_html=True)

    block_options = [
        f"#{b.header.index}  —  {b.hash[:20]}..." for b in bc.chain
    ]
    selected = st.selectbox("Selecciona bloque", block_options,
                            label_visibility="collapsed")
    idx = int(selected.split("—")[0].strip().replace("#", ""))
    block = bc.chain[idx]

    # Header del bloque
    is_genesis = idx == 0
    accent = "#00ff88" if is_genesis else "#4488ff"

    st.markdown(f"""
    <div style="
        background:#16161f;
        border:1px solid #2a2a3a;
        border-top:3px solid {accent};
        border-radius:10px;
        padding:20px 24px;
        margin-bottom:16px;
    ">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;">
            <div>
                <div style="font-family:'Space Mono',monospace;font-size:9px;color:#44445a;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">
                    {'BLOQUE GÉNESIS' if is_genesis else f'BLOQUE #{block.header.index}'}
                </div>
                <div style="font-family:'Space Mono',monospace;font-size:13px;color:{accent};word-break:break-all;margin-bottom:10px;">
                    {block.hash}
                </div>
                <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;">
                    prev: {block.header.previous_hash[:32]}...
                </div>
            </div>
        </div>
        <div style="display:flex;gap:24px;margin-top:16px;flex-wrap:wrap;">
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Nonce</div>
                <div style="color:#ffaa00;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{block.header.nonce:,}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Dificultad</div>
                <div style="color:#e8e8f0;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{block.header.difficulty}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Transacciones</div>
                <div style="color:#e8e8f0;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{len(block.transactions)}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Merkle root</div>
                <div style="color:#8888aa;font-size:11px;font-family:'Space Mono',monospace;">{block.header.merkle_root[:24]}...</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Transacciones del bloque
    st.markdown(f"""
    <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;
    text-transform:uppercase;letter-spacing:0.1em;margin-bottom:10px;">
        {len(block.transactions)} transacción(es) en este bloque
    </div>
    """, unsafe_allow_html=True)

    for tx in block.transactions:
        is_cb = tx.is_coinbase
        tx_accent = "#00ff88" if is_cb else "#4488ff"
        tx_type = "COINBASE" if is_cb else "TRANSFER"

        with st.expander(
            f"{'⚡' if is_cb else '→'} {tx_type}  ·  {tx.tx_id[:24]}..."
        ):
            st.markdown(f"""
            <div style="font-family:'Space Mono',monospace;">
                <div style="margin-bottom:12px;">
                    <span style="
                        background:{tx_accent}18;border:1px solid {tx_accent}44;
                        color:{tx_accent};border-radius:4px;
                        padding:2px 8px;font-size:9px;font-weight:700;
                        text-transform:uppercase;letter-spacing:0.08em;
                    ">{tx_type}</span>
                </div>
                <div style="color:#44445a;font-size:9px;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:3px;">TX ID</div>
                <div style="color:#8888aa;font-size:10px;word-break:break-all;margin-bottom:12px;">{tx.tx_id}</div>
            """, unsafe_allow_html=True)

            if not is_cb:
                st.markdown(f"""
                <div style="color:#44445a;font-size:9px;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:3px;">Emisor</div>
                <div style="color:#8888aa;font-size:10px;word-break:break-all;margin-bottom:8px;">{tx.sender_address}</div>
                <div style="color:#ffaa00;font-size:10px;">Fee: {tx.fee} coins</div>
                """, unsafe_allow_html=True)

            st.markdown('<div style="margin-top:10px;">', unsafe_allow_html=True)
            for out in tx.outputs:
                st.markdown(f"""
                <div style="
                    background:#0a0a0f;border:1px solid #2a2a3a;
                    border-radius:6px;padding:10px 14px;margin-bottom:6px;
                    display:flex;justify-content:space-between;align-items:center;
                ">
                    <div style="color:#8888aa;font-size:9px;word-break:break-all;flex:1;">
                        → {out.address[:32]}...
                    </div>
                    <div style="color:#00ff88;font-size:15px;font-weight:700;margin-left:16px;">
                        {out.amount} <span style="color:#44445a;font-size:9px;">coins</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown('</div></div>', unsafe_allow_html=True)


def _render_address_lookup(bc):
    st.markdown(section_header(
        "Buscar dirección",
        "Balance derivado de UTXOs · nunca almacenado directamente",
        "#00ff88"
    ), unsafe_allow_html=True)

    all_wallets = _all_wallets()
    addr_to_wallet = {w.address: w for w in all_wallets}

    if all_wallets:
        options = {
            f"{w.label}  ·  {w.address[:20]}...": w.address
            for w in all_wallets
        }
        selected = st.selectbox("Wallet", list(options.keys()),
                                label_visibility="collapsed")
        address = options[selected]
    else:
        address = st.text_input("Dirección hex (64 chars)",
                                label_visibility="collapsed")

    if not address:
        return

    balance = bc.get_balance(address)
    utxos = bc.utxo_set.get_utxos(address)
    history = bc.get_transactions_for_address(address)
    w = addr_to_wallet.get(address)

    # Tarjeta de wallet
    st.markdown(f"""
    <div style="
        background:#16161f;border:1px solid #2a2a3a;
        border-left:3px solid #00ff88;border-radius:12px;
        padding:24px 28px;margin-bottom:20px;
    ">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;">
            <div>
                <div style="font-family:'Syne',sans-serif;font-size:20px;font-weight:700;color:#e8e8f0;margin-bottom:8px;">
                    {w.label if w else 'Dirección desconocida'}
                </div>
                <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;word-break:break-all;">
                    {address}
                </div>
            </div>
            <div style="text-align:right;">
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Balance</div>
                <div style="color:#00ff88;font-size:32px;font-weight:700;font-family:'Space Mono',monospace;">{balance:.2f}</div>
                <div style="color:#44445a;font-size:10px;font-family:'Space Mono',monospace;">coins</div>
            </div>
        </div>
        <div style="display:flex;gap:20px;margin-top:16px;padding-top:16px;border-top:1px solid #2a2a3a;">
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">UTXOs activos</div>
                <div style="color:#4488ff;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{len(utxos)}</div>
            </div>
            <div>
                <div style="color:#44445a;font-size:9px;font-family:'Space Mono',monospace;text-transform:uppercase;letter-spacing:0.1em;">Transacciones</div>
                <div style="color:#e8e8f0;font-size:18px;font-weight:700;font-family:'Space Mono',monospace;">{len(history)}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # UTXOs no gastados
    if utxos:
        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;
        text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px;">
            UTXOs no gastados
        </div>
        """, unsafe_allow_html=True)
        for u in utxos:
            st.markdown(f"""
            <div style="
                background:#0a0a0f;border:1px solid #2a2a3a;border-radius:6px;
                padding:10px 14px;margin-bottom:4px;
                display:flex;justify-content:space-between;align-items:center;
                font-family:'Space Mono',monospace;
            ">
                <div style="color:#44445a;font-size:10px;">{u.utxo_key()}</div>
                <div style="color:#00ff88;font-size:14px;font-weight:700;">{u.amount} <span style="color:#44445a;font-size:9px;">coins</span></div>
            </div>
            """, unsafe_allow_html=True)

    # Historial de transacciones
    if history:
        st.markdown(f"""
        <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;
        text-transform:uppercase;letter-spacing:0.1em;margin:16px 0 8px 0;">
            Historial ({len(history)} txs)
        </div>
        """, unsafe_allow_html=True)

        for entry in history:
            is_cb = entry["is_coinbase"]
            for out in entry["outputs"]:
                is_received = out["address"] == address
                direction = "← recibido" if is_received else "→ enviado"
                dir_color = "#00ff88" if is_received else "#ff4466"
                amount_sign = "+" if is_received else "-"

                st.markdown(f"""
                <div style="
                    background:#16161f;border:1px solid #2a2a3a;border-radius:8px;
                    padding:14px 16px;margin-bottom:6px;
                    display:flex;justify-content:space-between;align-items:center;
                    font-family:'Space Mono',monospace;
                ">
                    <div>
                        <div style="color:#44445a;font-size:9px;margin-bottom:4px;">
                            Bloque #{entry['block_index']} · {'COINBASE' if is_cb else entry['tx_id'][:16]+'...'}
                        </div>
                        <div style="color:{dir_color};font-size:10px;">{direction}</div>
                    </div>
                    <div style="color:{dir_color};font-size:18px;font-weight:700;">
                        {amount_sign}{out['amount']} <span style="color:#44445a;font-size:9px;">coins</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)


def _render_validation_panel(bc):
    st.markdown(section_header(
        "Validación de integridad",
        "Verifica que ningún bloque ha sido alterado",
        "#ff4466"
    ), unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:18px;margin-bottom:14px;">
            <div style="color:#e8e8f0;font-family:'Syne',sans-serif;font-weight:700;margin-bottom:8px;">Validación completa</div>
            <div style="color:#8888aa;font-family:'Space Mono',monospace;font-size:10px;line-height:1.8;">
                · Recalcula hashes de toda la cadena<br>
                · Verifica encadenamiento de bloques<br>
                · Confirma que PoW es válido<br>
                · Detecta cualquier alteración
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Ejecutar validación completa",
                     type="primary", use_container_width=True):
            result = BlockValidator.validate_chain(bc)
            if result.is_valid:
                st.success(
                    f"Cadena íntegra ✓ — {bc.height} bloques verificados"
                )
            else:
                st.error(f"{len(result.errors)} error(es) encontrados:")
                for err in result.errors:
                    st.markdown(f"""
                    <div style="background:#ff446610;border:1px solid #ff446640;
                    border-radius:6px;padding:10px 14px;margin-bottom:4px;
                    font-family:'Space Mono',monospace;font-size:11px;color:#ff4466;">
                        ✗ {err}
                    </div>
                    """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="background:#16161f;border:1px solid #2a2a3a;border-radius:10px;padding:18px;margin-bottom:14px;">
            <div style="color:#e8e8f0;font-family:'Syne',sans-serif;font-weight:700;margin-bottom:8px;">¿Cómo funciona?</div>
            <div style="color:#8888aa;font-family:'Space Mono',monospace;font-size:10px;line-height:1.8;">
                Cada bloque contiene el hash SHA-256 del bloque anterior. Si alguien altera un bloque histórico, su hash cambia y rompe el enlace con el siguiente — la cadena queda inválida. Esto hace la blockchain inmutable.
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Estado por bloque
    st.markdown("""
    <div style="font-family:'Space Mono',monospace;font-size:10px;color:#44445a;
    text-transform:uppercase;letter-spacing:0.1em;margin:16px 0 10px 0;">
        Estado por bloque
    </div>
    """, unsafe_allow_html=True)

    for i, block in enumerate(bc.chain):
        recalc = block.calculate_hash()
        hash_ok = recalc == block.hash
        pow_ok = block.is_valid_proof()
        chain_ok = (
            i == 0 or
            block.header.previous_hash == bc.chain[i-1].hash
        )
        all_ok = hash_ok and pow_ok and chain_ok
        accent = "#00ff88" if all_ok else "#ff4466"
        label = "GÉNESIS" if i == 0 else f"#{block.header.index}"

        st.markdown(f"""
        <div style="
            background:#16161f;border:1px solid #2a2a3a;
            border-left:3px solid {accent};border-radius:8px;
            padding:12px 16px;margin-bottom:6px;
            display:flex;justify-content:space-between;align-items:center;
            font-family:'Space Mono',monospace;
        ">
            <div style="color:#e8e8f0;font-size:12px;font-weight:700;">{label}</div>
            <div style="display:flex;gap:8px;">
                <span style="color:{'#00ff88' if hash_ok else '#ff4466'};font-size:10px;">hash {'✓' if hash_ok else '✗'}</span>
                <span style="color:#44445a;">·</span>
                <span style="color:{'#00ff88' if pow_ok else '#ff4466'};font-size:10px;">PoW {'✓' if pow_ok else '✗'}</span>
                <span style="color:#44445a;">·</span>
                <span style="color:{'#00ff88' if chain_ok else '#ff4466'};font-size:10px;">enlace {'✓' if chain_ok else '✗'}</span>
            </div>
            <div style="color:#44445a;font-size:9px;">{block.hash[:16]}...</div>
        </div>
        """, unsafe_allow_html=True)