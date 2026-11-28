p = "/home/sandbox/nayzak-src/index.html"
t = open(p, encoding="utf-8").read()

def rep(old, new):
    global t
    assert old in t, "MISSING: " + old[:80]
    assert t.count(old) == 1, "DUP: " + old[:80]
    t = t.replace(old, new)

# ---------- admin stores card HTML (after admin-settings card) ----------
rep('''      <div class="bg-white rounded-2xl border border-slate-200 p-5 overflow-x-auto">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 class="font-extrabold text-slate-800">برج مراقبة العمليات والأسطول</h3>''',
'''      <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
        <div class="flex items-center justify-between"><h3 class="font-extrabold">المتاجر والمنيوهات والعروض</h3><span id="stores-count" class="text-xs text-slate-500"></span></div>
        <form class="grid grid-cols-2 sm:grid-cols-6 gap-2" onsubmit="return admAddStore(event)">
          <input name="name" required placeholder="اسم المحل" class="border border-slate-300 rounded-xl px-3 py-2 text-sm" />
          <select name="kind" class="border border-slate-300 rounded-xl px-2 py-2 text-sm"><option value="restaurant">مطعم</option><option value="supermarket">سوبر ماركت</option></select>
          <select name="area" class="border border-slate-300 rounded-xl px-2 py-2 text-sm"><option value="new_damietta">دمياط الجديدة</option><option value="old_damietta">دمياط القديمة</option><option value="ras_el_bar">راس البر</option></select>
          <input name="address" placeholder="العنوان" class="border border-slate-300 rounded-xl px-3 py-2 text-sm" />
          <input name="lat" dir="ltr" placeholder="lat" class="border border-slate-300 rounded-xl px-2 py-2 text-sm" />
          <input name="lng" dir="ltr" placeholder="lng" class="border border-slate-300 rounded-xl px-2 py-2 text-sm" />
          <button class="col-span-2 sm:col-span-6 py-2 rounded-xl bg-slate-900 text-white font-bold text-sm">إضافة محل</button>
        </form>
        <div class="flex gap-2 items-center">
          <label class="text-xs font-bold text-slate-500">المحل:</label>
          <select id="adm-store-sel" onchange="admStoreSel=this.value;renderAdminStores()" class="flex-1 border border-slate-300 rounded-xl px-2 py-2 text-sm"></select>
        </div>
        <div id="adm-store-panel" class="space-y-3"></div>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 p-5 overflow-x-auto">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 class="font-extrabold text-slate-800">برج مراقبة العمليات والأسطول</h3>''')

# ---------- admin stores JS (before renderAdmin) ----------
rep('''    function renderAdmin() {''',
'''    /* ---------- إدارة المتاجر ---------- */
    let admStoreSel = null;
    async function reloadCatalog() {
      const [so, ct, it, of] = await Promise.all([
        sb.from("nayzak_stores").select("*").eq("active", true),
        sb.from("nayzak_store_categories").select("*").order("sort", { ascending: true }),
        sb.from("nayzak_store_items").select("*").eq("active", true),
        sb.from("nayzak_offers").select("*").eq("active", true)
      ]);
      if (!so.error) data.stores = so.data || [];
      if (!ct.error) data.storeCats = ct.data || [];
      if (!it.error) data.storeItems = it.data || [];
      if (!of.error) data.offers = of.data || [];
      renderCatalog(); renderAdminStores();
    }
    async function admAddStore(ev) {
      ev.preventDefault(); const f = ev.target;
      const row = { name: f.name.value.trim(), kind: f.kind.value, area: f.area.value, address: f.address.value.trim() || null,
        lat: parseFloat(f.lat.value) || null, lng: parseFloat(f.lng.value) || null };
      const { error } = await sb.from("nayzak_stores").insert(row);
      if (error) return toast(errMsg(error));
      f.reset(); toast("اتضاف المحل"); await reloadCatalog();
      return false;
    }
    async function admAddCategory(ev, storeId) {
      ev.preventDefault(); const f = ev.target;
      const { error } = await sb.from("nayzak_store_categories").insert({ store_id: storeId, name: f.cname.value.trim(), sort: parseInt(f.csort.value, 10) || 0 });
      if (error) return toast(errMsg(error));
      f.reset(); toast("اتضاف القسم"); await reloadCatalog();
      return false;
    }
    async function admAddItem(ev, catId) {
      ev.preventDefault(); const f = ev.target;
      const pv = f.iprice.value.trim();
      const { error } = await sb.from("nayzak_store_items").insert({ category_id: catId, name: f.iname.value.trim(), price: pv === "" ? null : parseInt(pv, 10) });
      if (error) return toast(errMsg(error));
      f.reset(); toast("اتضاف الصنف"); await reloadCatalog();
      return false;
    }
    async function admAddOffer(ev, storeId) {
      ev.preventDefault(); const f = ev.target;
      const row = { store_id: storeId, title: f.otitle.value.trim(),
        starts_at: f.ostart.value ? new Date(f.ostart.value).toISOString() : null,
        ends_at: f.oend.value ? new Date(f.oend.value + "T23:59:59").toISOString() : null };
      const { error } = await sb.from("nayzak_offers").insert(row);
      if (error) return toast(errMsg(error));
      f.reset(); toast("اتضاف العرض"); await reloadCatalog();
      return false;
    }
    async function admToggle(table, id, field, val) {
      const patch = {}; patch[field] = val;
      const { error } = await sb.from(table).update(patch).eq("id", id);
      if (error) return toast(errMsg(error));
      await reloadCatalog();
    }
    function renderAdminStores() {
      const sel = document.getElementById("adm-store-sel");
      if (!sel || !me || me.role !== "admin") return;
      const stores = data.stores || [];
      document.getElementById("stores-count").textContent = stores.length + " محل";
      if (!admStoreSel || !stores.find(s => s.id === admStoreSel)) admStoreSel = stores.length ? stores[0].id : null;
      sel.innerHTML = stores.map(s => '<option value="' + esc(s.id) + '"' + (s.id === admStoreSel ? " selected" : "") + '>' + esc(s.name) + ' (' + esc({new_damietta:"جديدة",old_damietta:"قديمة",ras_el_bar:"راس البر"}[s.area] || s.area) + ')</option>').join("");
      const st = stores.find(s => s.id === admStoreSel);
      const panel = document.getElementById("adm-store-panel");
      if (!st) { panel.innerHTML = '<p class="text-xs text-slate-400">لا توجد محلات. ضيف أول محل من الفورم فوق.</p>'; return; }
      const cats = (data.storeCats || []).filter(c => c.store_id === st.id);
      const offs = (data.offers || []).filter(o => o.store_id === st.id);
      panel.innerHTML =
        cats.map(c => {
          const items = (data.storeItems || []).filter(i => i.category_id === c.id);
          return '<div class="border border-slate-200 rounded-xl p-3 space-y-2">' +
            '<div class="flex items-center justify-between"><b class="text-sm">' + esc(c.name) + '</b>' +
            '<button onclick="admToggle(\'nayzak_store_categories\',\'' + esc(c.id) + '\',\'active\',false)" class="text-xs text-red-500 font-bold">حذف القسم</button></div>' +
            items.map(i => '<div class="flex items-center justify-between gap-2 text-xs">' +
              '<span>' + esc(i.name) + ' — ' + (i.price != null ? fmt(i.price) + ' ج.م' : "بدون سعر") + '</span>' +
              '<span class="flex items-center gap-2">' +
              '<label class="flex items-center gap-1"><input type="checkbox" ' + (i.verified ? "checked " : "") + 'onchange="admToggle(\'nayzak_store_items\',\'' + esc(i.id) + '\',\'verified\',this.checked)" />سعر مؤكد</label>' +
              '<button onclick="admToggle(\'nayzak_store_items\',\'' + esc(i.id) + '\',\'active\',false)" class="text-red-500 font-bold">حذف</button></span></div>').join("") +
            '<form class="flex gap-2" onsubmit="return admAddItem(event,\'' + esc(c.id) + '\')">' +
            '<input name="iname" required placeholder="صنف جديد" class="flex-1 border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
            '<input name="iprice" dir="ltr" placeholder="السعر" class="w-20 border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
            '<button class="px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-bold">+</button></form></div>';
        }).join("") +
        '<form class="flex gap-2" onsubmit="return admAddCategory(event,\'' + esc(st.id) + '\')">' +
          '<input name="cname" required placeholder="قسم جديد (مثال: ساندوتشات)" class="flex-1 border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
          '<input name="csort" dir="ltr" placeholder="ترتيب" class="w-16 border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
          '<button class="px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-bold">إضافة قسم</button></form>' +
        '<div class="border-t border-slate-100 pt-3 space-y-2"><b class="text-sm">العروض</b>' +
          offs.map(o => '<div class="flex items-center justify-between text-xs"><span>🏷️ ' + esc(o.title) + (o.starts_at ? " · من " + esc(o.starts_at.slice(0,10)) : "") + (o.ends_at ? " حتى " + esc(o.ends_at.slice(0,10)) : "") + '</span>' +
            '<button onclick="admToggle(\'nayzak_offers\',\'' + esc(o.id) + '\',\'active\',false)" class="text-red-500 font-bold">إيقاف</button></div>').join("") +
          '<form class="grid grid-cols-1 sm:grid-cols-4 gap-2" onsubmit="return admAddOffer(event,\'' + esc(st.id) + '\')">' +
            '<input name="otitle" required placeholder="نص العرض (مثال: خصم 20% على الوجبات)" class="border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
            '<input name="ostart" type="date" class="border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
            '<input name="oend" type="date" class="border border-slate-300 rounded-lg px-2 py-1.5 text-xs" />' +
            '<button class="px-3 py-1.5 rounded-lg bg-orange-500 text-white text-xs font-bold">إضافة عرض</button></form></div>';
    }

    function renderAdmin() {''')

open(p, "w", encoding="utf-8").write(t)
import re
js = '\n'.join(re.findall(r'<script>(.*?)</script>', t, re.S))
open('/tmp/app.js','w').write(js)
print("part3 ok")
