p = "/home/sandbox/nayzak-src/index.html"
t = open(p, encoding="utf-8").read()

def rep(old, new):
    global t
    assert old in t, "MISSING: " + old[:80]
    assert t.count(old) == 1, "DUP: " + old[:80]
    t = t.replace(old, new)

# 1. Pickup buttons: keep only current location
rep('''            <div class="grid grid-cols-3 gap-2 text-xs font-bold" id="pickup-modes">
              
              <button type="button" data-mode="current" onclick="setPickupMode('current')" class="pm-btn py-2 rounded-xl border"><svg class='ic' viewBox='0 0 24 24' aria-hidden='true'><path d='M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z'/><circle cx='12' cy='9.5' r='2.5'/></svg> موقعي الحالي</button>
              <button type="button" data-mode="map" onclick="setPickupMode('map')" class="pm-btn py-2 rounded-xl border"><svg class='ic' viewBox='0 0 24 24' aria-hidden='true'><path d='M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z'/><path d='M9 4v14M15 6v14'/></svg> من الخريطة</button>
            </div>''',
'''            <div class="grid grid-cols-1 gap-2 text-xs font-bold" id="pickup-modes">
              <button type="button" data-mode="current" onclick="locateMe()" class="pm-btn py-2 rounded-xl border bg-orange-500 text-white border-orange-500"><svg class='ic' viewBox='0 0 24 24' aria-hidden='true'><path d='M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z'/><circle cx='12' cy='9.5' r='2.5'/></svg> موقعي الحالي</button>
            </div>''')

# 2. Destination buttons: keep only current location
rep('''              <div class="grid grid-cols-2 gap-1 text-[11px] font-bold mb-1.5" id="dest-modes">
                
                <button type="button" data-mode="map" onclick="setDestMode('map')" class="dm-btn py-1.5 rounded-lg border"><svg class='ic' viewBox='0 0 24 24' aria-hidden='true'><path d='M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z'/><path d='M9 4v14M15 6v14'/></svg> من الخريطة</button>
              </div>''',
'''              <div class="grid grid-cols-1 gap-1 text-[11px] font-bold mb-1.5" id="dest-modes">
                <button type="button" data-mode="current" onclick="locateDest()" class="dm-btn py-1.5 rounded-lg border bg-orange-500 text-white border-orange-500"><svg class='ic' viewBox='0 0 24 24' aria-hidden='true'><path d='M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z'/><circle cx='12' cy='9.5' r='2.5'/></svg> موقعي الحالي</button>
              </div>''')

# 3. Defaults
rep('let pickup = { mode: "map", coords: null, label: "" };', 'let pickup = { mode: "current", coords: null, label: "" };')
rep('let dest = { mode: "map", coords: null, label: "" };', 'let dest = { mode: "current", coords: null, label: "" };')
rep('''      setPickupMode("map");
      setDestMode("map");''',
'''      setPickupMode("current");
      setDestMode("current");''')

# 4. setDestMode: current branch
rep('''      if (m === "preset") { dest.coords = null; dest.label = ""; setDestHint(""); if (mapTarget === "dest") mapTarget = "origin"; }
      else {''',
'''      if (m === "preset") { dest.coords = null; dest.label = ""; setDestHint(""); if (mapTarget === "dest") mapTarget = "origin"; }
      else if (m === "current") { dest.coords = null; dest.label = ""; el.classList.remove("hidden"); el.textContent = "جاري تحديد الموقع..."; locateDest(); }
      else {''')

# 5. locateDest + pickup error text without map fallback
rep('''        setPickupHint("تعذر تحديد موقعك (تأكد من إذن الموقع). يمكنك اختيار نقطة من الخريطة.", "bg-red-50 text-red-700");''',
'''        setPickupHint("تعذر تحديد موقعك (تأكد من إذن الموقع).", "bg-red-50 text-red-700");''')
rep('''    /* ---------- Delivery location ---------- */''',
'''    function locateDest() {
      if (!navigator.geolocation) return setDestHint("المتصفح لا يدعم تحديد الموقع.", "bg-red-50 text-red-700");
      setDestHint("جاري تحديد موقعك...", "bg-sky-50 text-sky-800");
      navigator.geolocation.getCurrentPosition(pos => {
        if (dest.mode !== "current") return;
        dest.coords = [pos.coords.latitude, pos.coords.longitude];
        dest.label = "موقعي الحالي (" + fmtCoords(dest.coords) + ")";
        setDestHint("تم تحديد موقعك الحالي للتسليم.", "bg-sky-50 text-sky-800");
        const el = document.getElementById("dest-custom"); if (el) { el.classList.remove("hidden"); el.textContent = dest.label; }
        updateMapAndPrice();
      }, () => {
        if (dest.mode !== "current") return;
        setDestHint("تعذر تحديد موقعك (تأكد من إذن الموقع).", "bg-red-50 text-red-700");
        const el = document.getElementById("dest-custom"); if (el) el.textContent = "تعذر تحديد الموقع";
      }, { enableHighAccuracy: true, timeout: 10000 });
    }
    /* ---------- Delivery location ---------- */''')

# 6. dKey must treat current as custom (two places)
rep('''      const dKey = dest.mode === "map" ? "custom" : document.getElementById("destination").value;
      if (dKey === "custom" && !dest.coords) return toast("اضغط على الخريطة لتحديد مكان التسليم أولاً.");''',
'''      const dKey = dest.mode === "preset" ? document.getElementById("destination").value : "custom";
      if (dKey === "custom" && !dest.coords) return toast("فعّل تحديد الموقع (GPS) لتحديد مكان التسليم أولاً.");''')
rep('''      const dKey = dest.mode === "map" ? "custom" : document.getElementById("destination").value;
      const tKey = document.getElementById("truckType").value;''',
'''      const dKey = dest.mode === "preset" ? document.getElementById("destination").value : "custom";
      const tKey = document.getElementById("truckType").value;''')

# 7. Catalog checkout: store mode so map clicks never override the store point
rep('''      if (st.lat != null && st.lng != null) {
        pickup.mode = "map"; pickup.coords = [Number(st.lat), Number(st.lng)]; pickup.label = st.name + (st.address ? " - " + st.address : "");
      }''',
'''      if (st.lat != null && st.lng != null) {
        pickup.mode = "store"; pickup.coords = [Number(st.lat), Number(st.lng)]; pickup.label = st.name + (st.address ? " - " + st.address : "");
      }''')

open(p, "w", encoding="utf-8").write(t)
import re
js = '\n'.join(re.findall(r'<script>(.*?)</script>', t, re.S))
open('/tmp/app.js','w').write(js)
print("gps patch ok")
