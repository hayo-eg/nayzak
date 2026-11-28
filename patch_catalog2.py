import re
p = "/home/sandbox/nayzak-src/index.html"
t = open(p, encoding="utf-8").read()

def rep(old, new):
    global t
    assert old in t, "MISSING: " + old[:80]
    assert t.count(old) == 1, "DUP: " + old[:80]
    t = t.replace(old, new)

# cleanup leftover garbage line from part 1
rep('''      data.stores = (arguments.length ? null : null, (typeof arguments === "undefined" || true) && []) || [];
''', "")

# ---------- order details block helper + catalog JS (insert before renderShipperList) ----------
rep('''    function renderShipperList() {''',
'''    /* ---------- أوردر العميل + أصناف الكتالوج ---------- */
    function orderDetailsBlock(s) {
      let h = "";
      if (s.order_text) h += '<div class="text-xs bg-orange-50 border border-orange-100 rounded-xl p-2.5 text-slate-700 whitespace-pre-line">📝 ' + esc(s.order_text) + '</div>';
      if (s.items && s.items.length) h += '<div class="text-xs text-slate-600 space-y-0.5">' + s.items.map(x => '<div class="flex justify-between gap-2"><span>' + esc(String(x.qty)) + ' × ' + esc(x.name) + '</span><span class="tabular-nums">' + fmt(x.price * x.qty) + ' ج.م</span></div>').join("") + '</div>';
      if ((s.items_total || 0) > 0) h += '<div class="text-xs font-bold text-slate-700">يحصّل من العميل: ' + fmt(s.price + s.items_total) + ' ج.م <span class="font-semibold text-slate-500">(أصناف ' + fmt(s.items_total) + ' + توصيل ' + fmt(s.price) + ')</span></div>';
      return h;
    }

    /* ---------- كتالوج المحلات ---------- */
    const AREAS = [["new_damietta", "دمياط الجديدة"], ["old_damietta", "دمياط القديمة"], ["ras_el_bar", "راس البر"]];
    const KINDS = [["restaurant", "مطاعم"], ["supermarket", "سوبر ماركت"]];
    let catState = { area: "new_damietta", kind: "restaurant", storeId: null, catId: null };
    let cart = { storeId: null, lines: {} };

    function cartTotal() { return Object.keys(cart.lines).reduce((a, id) => { const it = (data.storeItems || []).find(x => x.id === id); return it ? a + it.price * cart.lines[id] : a; }, 0); }
    function cartPayload() {
      return Object.keys(cart.lines).map(id => { const it = (data.storeItems || []).find(x => x.id === id); return it ? { name: it.name, price: it.price, qty: cart.lines[id] } : null; }).filter(Boolean);
    }
    function cartCount() { return Object.values(cart.lines).reduce((a, n) => a + n, 0); }
    function syncTotals(deliveryPrice) {
      const it = cartTotal();
      const rowEl = document.getElementById("calc-items-row");
      if (rowEl) { rowEl.classList.toggle("hidden", it <= 0); if (it > 0) document.getElementById("calc-items").innerText = it.toLocaleString("en-US"); }
      const tot = document.getElementById("calc-total");
      if (tot) tot.innerText = deliveryPrice == null ? (it > 0 ? it.toLocaleString("en-US") : "—") : (deliveryPrice + it).toLocaleString("en-US");
    }
    function setCatArea(a) { catState.area = a; renderCatalog(); }
    function setCatKind(k) { catState.kind = k; renderCatalog(); }
    function openStore(id) {
      if (cart.storeId && cart.storeId !== id && cartCount() > 0 && !confirm("عندك أصناف في السلة من محل تاني. فتح محل جديد هيفضي السلة. متأكد؟")) return;
      if (cart.storeId !== id) cart = { storeId: id, lines: {} };
      catState.storeId = id; catState.catId = null; renderCatalog();
    }
    function closeStore() { catState.storeId = null; renderCatalog(); }
    function setCat(c) { catState.catId = c; renderCatalog(); }
    function bumpItem(id, d) {
      cart.lines[id] = (cart.lines[id] || 0) + d;
      if (cart.lines[id] <= 0) delete cart.lines[id];
      renderCatalog(); updateMapAndPrice();
    }
    function activeOffers(storeId) {
      const now = new Date().toISOString();
      return (data.offers || []).filter(o => o.store_id === storeId && (!o.starts_at || o.starts_at <= now) && (!o.ends_at || o.ends_at >= now));
    }
    function renderCatalog() {
      const areasEl = document.getElementById("cat-areas"); if (!areasEl) return;
      setHTML(areasEl, AREAS.map(a => '<button onclick="setCatArea(\'' + a[0] + '\')" class="text-xs font-bold px-3 py-1.5 rounded-full border ' + (catState.area === a[0] ? "bg-slate-900 text-white border-slate-900" : "bg-white text-slate-600 border-slate-300") + '">' + a[1] + '</button>').join(""));
      setHTML(document.getElementById("cat-kinds"), KINDS.map(k => '<button onclick="setCatKind(\'' + k[0] + '\')" class="text-xs font-bold px-3 py-1.5 rounded-full border ' + (catState.kind === k[0] ? "bg-orange-500 text-white border-orange-500" : "bg-white text-slate-600 border-slate-300") + '">' + k[1] + '</button>').join(""));
      const storesEl = document.getElementById("cat-stores"), viewEl = document.getElementById("cat-store-view");
      if (catState.storeId) { storesEl.classList.add("hidden"); } else { storesEl.classList.remove("hidden"); viewEl.classList.add("hidden"); }
      const list = (data.stores || []).filter(s => s.area === catState.area && s.kind === catState.kind);
      if (!catState.storeId) {
        setHTML(storesEl, list.length ? list.map(s => {
          const offs = activeOffers(s.id);
          return '<button onclick="openStore(\'' + esc(s.id) + '\')" class="text-right border border-slate-200 rounded-2xl p-4 space-y-1 hover:shadow-md transition bg-white">' +
            '<div class="font-extrabold text-slate-800">' + esc(s.name) + '</div>' +
            '<div class="text-xs text-slate-500">' + esc(s.address || "") + '</div>' +
            (offs.length ? '<div class="text-xs font-bold text-orange-600">🏷️ ' + esc(offs[0].title) + '</div>' : "") +
            '</button>';
        }).join("") : emptyBox("لا توجد محلات هنا لسه."));
        return;
      }
      viewEl.classList.remove("hidden");
      const st = (data.stores || []).find(s => s.id === catState.storeId);
      if (!st) { catState.storeId = null; renderCatalog(); return; }
      const cats = (data.storeCats || []).filter(c => c.store_id === st.id);
      if (!catState.catId || !cats.find(c => c.id === catState.catId)) catState.catId = cats.length ? cats[0].id : null;
      const items = (data.storeItems || []).filter(i => i.category_id === catState.catId);
      const offs = activeOffers(st.id);
      const lines = cartPayload(), tot = cartTotal();
      setHTML(viewEl,
        '<div class="flex items-center justify-between"><h3 class="font-extrabold text-slate-800">' + esc(st.name) + '</h3><button onclick="closeStore()" class="text-xs font-bold px-3 py-1.5 rounded-lg bg-slate-100 text-slate-600">← كل المحلات</button></div>' +
        (st.address ? '<p class="text-xs text-slate-500">' + esc(st.address) + '</p>' : "") +
        offs.map(o => '<div class="text-xs font-bold bg-orange-50 border border-orange-200 text-orange-700 rounded-xl px-3 py-2">🏷️ ' + esc(o.title) + (o.ends_at ? ' · حتى ' + esc(o.ends_at.slice(0, 10)) : "") + '</div>').join("") +
        (cats.length ? '<div class="flex gap-2 flex-wrap">' + cats.map(c => '<button onclick="setCat(\'' + esc(c.id) + '\')" class="text-xs font-bold px-3 py-1.5 rounded-full border ' + (catState.catId === c.id ? "bg-slate-900 text-white border-slate-900" : "bg-white text-slate-600 border-slate-300") + '">' + esc(c.name) + '</button>').join("") + '</div>' : "") +
        '<div class="divide-y divide-slate-100 border border-slate-200 rounded-2xl overflow-hidden">' +
          (items.length ? items.map(i => {
            const q = cart.lines[i.id] || 0;
            return '<div class="flex items-center justify-between gap-2 px-3 py-2.5 bg-white">' +
              '<div><div class="text-sm font-bold text-slate-800">' + esc(i.name) + '</div>' +
              '<div class="text-xs text-slate-500 tabular-nums">' + (i.price != null ? fmt(i.price) + ' ج.م' : "السعر عند الطلب") + (i.verified ? "" : ' · <span class="text-amber-600 font-semibold">سعر غير مؤكد</span>') + '</div></div>' +
              (i.price != null ? '<div class="flex items-center gap-2">' +
                (q ? '<button onclick="bumpItem(\'' + esc(i.id) + '\',-1)" class="w-7 h-7 rounded-lg bg-slate-100 font-extrabold">−</button><span class="tabular-nums font-extrabold text-sm">' + q + '</span>' : "") +
                '<button onclick="bumpItem(\'' + esc(i.id) + '\',1)" class="w-7 h-7 rounded-lg bg-orange-500 text-white font-extrabold">+</button></div>' : "") +
              '</div>';
          }).join("") : '<div class="px-3 py-4 text-center text-xs text-slate-400">لا توجد أصناف في هذا القسم بعد.</div>') +
        '</div>' +
        (lines.length ? '<div class="border border-orange-200 bg-orange-50 rounded-2xl p-3 space-y-2">' +
          lines.map(x => '<div class="flex justify-between text-xs text-slate-700"><span>' + esc(String(x.qty)) + ' × ' + esc(x.name) + '</span><span class="tabular-nums">' + fmt(x.price * x.qty) + ' ج.م</span></div>').join("") +
          '<div class="flex justify-between text-sm font-extrabold text-slate-900 border-t border-orange-200 pt-2"><span>إجمالي الأصناف</span><span class="tabular-nums">' + fmt(tot) + ' ج.م</span></div>' +
          '<button onclick="checkoutCatalog()" class="w-full py-2.5 rounded-xl bg-orange-500 hover:bg-orange-600 text-white font-extrabold text-sm">أكمل الطلب (رسوم التوصيل تتحسب في الخطوة الجاية) ←</button></div>' : "")
      );
    }
    function checkoutCatalog() {
      const st = (data.stores || []).find(s => s.id === cart.storeId);
      if (!st || !cartCount()) return;
      if (st.lat != null && st.lng != null) {
        pickup.mode = "map"; pickup.coords = [Number(st.lat), Number(st.lng)]; pickup.label = st.name + (st.address ? " - " + st.address : "");
      }
      const desc = "أوردر من " + st.name;
      document.getElementById("cargoDesc").value = desc.slice(0, 120);
      updateMapAndPrice();
      document.getElementById("wz1").scrollIntoView({ behavior: "smooth", block: "start" });
      toast("نقطة الاستلام اتظبطت على " + st.name + ". حدد مكان التسليم وأكمل الطلب.");
    }

    function renderShipperList() {''')

# ---------- inject orderDetailsBlock into the 3 card renderers ----------
rep('''          '<div class="text-xs text-slate-500">' + esc(truckLabel(s)) + ' · ' + esc(s.item_desc) + '</div>' +
          '<div class="text-xs text-slate-500">الطيار: ''',
'''          '<div class="text-xs text-slate-500">' + esc(truckLabel(s)) + ' · ' + esc(s.item_desc) + '</div>' + orderDetailsBlock(s) +
          '<div class="text-xs text-slate-500">الطيار: ''')
rep('''          '<div class="text-xs text-slate-500">' + esc(truckLabel(s)) + ' · ' + esc(s.distance) + ' كم · ' + esc(s.item_desc) +''',
'''          orderDetailsBlock(s) +
          '<div class="text-xs text-slate-500">' + esc(truckLabel(s)) + ' · ' + esc(s.distance) + ' كم · ' + esc(s.item_desc) +''')
rep('''          '<div class="text-xs text-slate-500">' + esc(s.item_desc) + '</div>' + '<div class="gps-status hidden text-xs font-bold rounded-lg px-3 py-2"></div>' + tripButtons(s) + step + '</div>';''',
'''          '<div class="text-xs text-slate-500">' + esc(s.item_desc) + '</div>' + orderDetailsBlock(s) + '<div class="gps-status hidden text-xs font-bold rounded-lg px-3 py-2"></div>' + tripButtons(s) + step + '</div>';''')

# ---------- waybill rows ----------
rep('''        row("على الخريطة", mapLinks(s).replace("mt-1","")) + row("طريقة الدفع", s.payment === "cash" ? "كاش" : "دفع إلكتروني") + row("القيمة", fmt(s.price) + " ج.م")''',
'''        (s.order_text ? row("الأوردر", esc(s.order_text)) : "") +
        (s.items && s.items.length ? row("الأصناف", s.items.map(x => esc(String(x.qty)) + " × " + esc(x.name)).join("، ")) : "") +
        ((s.items_total || 0) > 0 ? row("إجمالي الأصناف", fmt(s.items_total) + " ج.م") : "") +
        row("على الخريطة", mapLinks(s).replace("mt-1","")) + row("طريقة الدفع", s.payment === "cash" ? "كاش" : "دفع إلكتروني") + row("رسوم التوصيل", fmt(s.price) + " ج.م") + ((s.items_total || 0) > 0 ? row("الإجمالي", fmt(s.price + s.items_total) + " ج.م") : "")''')

open(p, "w", encoding="utf-8").write(t)
print("part2 ok")
