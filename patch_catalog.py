import re
p = "/home/sandbox/nayzak-src/index.html"
t = open(p, encoding="utf-8").read()

def rep(old, new):
    global t
    assert old in t, "MISSING ANCHOR: " + old[:80]
    assert t.count(old) == 1, "DUP ANCHOR: " + old[:80]
    t = t.replace(old, new)

# ---------- 1. Logo swaps: orange-on-transparent, no tile ----------
rep('<img src="assets/light/hayo-icon-192.png" alt="NAYZAK" class="w-10 h-10 rounded-xl shadow hy-light-only" /><img src="assets/dark/hayo-icon-192.png" alt="NAYZAK" class="w-10 h-10 rounded-xl shadow hy-dark-only" />',
    '<img src="assets/nayzak-logo-orange.png" alt="نيزك" class="h-9 w-auto" />')
rep('<span><img src="assets/light/hayo-logo-no-arabic.png" alt="NAYZAK" class="h-10 w-auto hy-light-only" /><img src="assets/dark/hayo-logo-no-arabic.png" alt="NAYZAK" class="h-10 w-auto hy-dark-only" /></span>',
    '<span><img src="assets/nayzak-logo-orange.png" alt="نيزك" class="h-10 w-auto" /></span>')
rep('<img src="assets/light/hayo-logo.png" alt="NAYZAK نيزك" class="mx-auto h-24 w-auto hy-light-only" /><img src="assets/dark/hayo-logo.png" alt="NAYZAK نيزك" class="mx-auto h-24 w-auto hy-dark-only" />',
    '<img src="assets/nayzak-logo-orange.png" alt="نيزك" class="mx-auto h-24 w-auto" />')

# ---------- 2. Catalog card at top of shipper view ----------
rep('''    <section id="view-shipper" class="space-y-6">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">''',
'''    <section id="view-shipper" class="space-y-6">
      <!-- Stores catalog -->
      <div class="bg-white rounded-2xl shadow-sm border border-slate-200 p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="font-extrabold text-lg text-slate-800">اطلب من المحلات</h2>
          <span class="hy-chip text-xs font-bold px-2.5 py-1 rounded-full">مطاعم وسوبر ماركت</span>
        </div>
        <div id="cat-areas" class="flex gap-2 flex-wrap"></div>
        <div id="cat-kinds" class="flex gap-2"></div>
        <div id="cat-stores" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3"></div>
        <div id="cat-store-view" class="hidden space-y-3"></div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">''')

# ---------- 3. Free-text order box in wz2 ----------
rep('''          <div>
            <label class="wz-small">وصف الطرد</label>
            <input type="text" id="cargoDesc" value="" placeholder="مثال: وجبة، أوراق، مفاتيح، دواء" class="w-full border border-slate-300 rounded-xl p-2.5 text-sm bg-slate-50" />
          </div>''',
'''          <div>
            <label class="wz-small">وصف الطرد</label>
            <input type="text" id="cargoDesc" value="" placeholder="مثال: وجبة، أوراق، مفاتيح، دواء" class="w-full border border-slate-300 rounded-xl p-2.5 text-sm bg-slate-50" />
          </div>
          <div>
            <label class="wz-small">اكتب الأوردر</label>
            <textarea id="orderText" rows="3" placeholder="اكتب طلبك هنا زي ما هتبعته في الشات... مثال: 2 شاورما فراخ + بطاطس وسط" class="w-full border border-slate-300 rounded-2xl p-3 text-sm bg-slate-50"></textarea>
            <p class="wz-sub mt-1">النص بيوصل للطيار زي ما كتبته بالظبط.</p>
          </div>''')

# ---------- 4. Fare breakdown: delivery fee + items + total ----------
rep('''            <div class="flex justify-between items-baseline pt-2 border-t border-slate-800">
              <span class="text-sm text-slate-300">التكلفة التقديرية:</span>
              <span class="text-2xl font-extrabold text-orange-400 tabular-nums"><span id="calc-price">1,450</span> ج.م</span>
            </div>''',
'''            <div class="flex justify-between text-sm pt-2 border-t border-slate-800">
              <span class="text-slate-300">رسوم التوصيل:</span>
              <span class="tabular-nums text-slate-100"><span id="calc-price">—</span> ج.م</span>
            </div>
            <div id="calc-items-row" class="hidden flex justify-between text-sm">
              <span class="text-slate-300">إجمالي الأصناف (تدفعها للمحل عن طريق الطيار):</span>
              <span class="tabular-nums text-slate-100"><span id="calc-items">0</span> ج.م</span>
            </div>
            <div class="flex justify-between items-baseline">
              <span class="text-sm text-slate-300">الإجمالي التقديري:</span>
              <span class="text-2xl font-extrabold text-orange-400 tabular-nums"><span id="calc-total">—</span> ج.م</span>
            </div>''')

# ---------- 5. updateMapAndPrice totals ----------
rep('''      if (!oLoc || !dLoc) {
        document.getElementById("calc-dist").innerText = "—";
        document.getElementById("calc-time").innerText = "—";
        document.getElementById("calc-price").innerText = "—";''',
'''      if (!oLoc || !dLoc) {
        document.getElementById("calc-dist").innerText = "—";
        document.getElementById("calc-time").innerText = "—";
        document.getElementById("calc-price").innerText = "—";
        syncTotals(null);''')
rep('''      document.getElementById("calc-price").innerText = price.toLocaleString("en-US");
      const priceWrap = document.getElementById("calc-price").parentElement;''',
'''      document.getElementById("calc-price").innerText = price.toLocaleString("en-US");
      syncTotals(price);
      const priceWrap = document.getElementById("calc-price").parentElement;''')

# ---------- 6. createShipment: order_text + items + store ----------
rep('''        item_desc: document.getElementById("cargoDesc").value.trim().slice(0, 120) || "طرد",
        payment: payMode === "cash" ? "cash" : "wallet"
      };''',
'''        item_desc: document.getElementById("cargoDesc").value.trim().slice(0, 120) || "طرد",
        order_text: document.getElementById("orderText").value.trim().slice(0, 500) || null,
        items: cartPayload(),
        items_total: cartTotal(),
        store_id: cart.storeId || null,
        payment: payMode === "cash" ? "cash" : "wallet"
      };''')

# ---------- 7. loadData: catalog tables ----------
rep('''        sb.from("nayzak_settings").select("*")
      ]);''',
'''        sb.from("nayzak_settings").select("*"),
        sb.from("nayzak_stores").select("*").eq("active", true),
        sb.from("nayzak_store_categories").select("*").order("sort", { ascending: true }),
        sb.from("nayzak_store_items").select("*").eq("active", true),
        sb.from("nayzak_offers").select("*").eq("active", true)
      ]);''')
rep('''      data.settings = data.settings || {}; if (!st.error && st.data) st.data.forEach(x => data.settings[x.key] = x.value);''',
'''      data.settings = data.settings || {}; if (!st.error && st.data) st.data.forEach(x => data.settings[x.key] = x.value);
      data.stores = (arguments.length ? null : null, (typeof arguments === "undefined" || true) && []) || [];
      data.stores = []; data.storeCats = []; data.storeItems = []; data.offers = [];''')

# loadData uses destructured [sh, pr, kc, sc, cm, st]; capture the 4 new results
rep('''      const [sh, pr, kc, sc, cm, st] = await Promise.all([''',
'''      const [sh, pr, kc, sc, cm, st, so, ct, it, of] = await Promise.all([''')
rep('''      data.stores = []; data.storeCats = []; data.storeItems = []; data.offers = [];''',
'''      if (!so.error) data.stores = so.data || [];
      if (!ct.error) data.storeCats = ct.data || [];
      if (!it.error) data.storeItems = it.data || [];
      if (!of.error) data.offers = of.data || [];''')

# ---------- 8. renderAll hooks ----------
rep('''      renderShipperList(); renderDriver(); renderAdmin(); hydrateGoodsImgs();''',
'''      renderShipperList(); renderDriver(); renderAdmin(); renderCatalog(); renderAdminStores(); hydrateGoodsImgs();''')

open(p, "w", encoding="utf-8").write(t)
print("anchors ok")
