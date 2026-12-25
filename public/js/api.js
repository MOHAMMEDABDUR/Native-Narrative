/* Native Narrative - Unified API Client, XSS Safety Helpers & Preview Bridge
 * Automatically connects to the real Flask + SQLite + ML backend (/api/*)
 * when running `python app.py`. If opened on a static-only preview server,
 * it cleanly switches to interactive local Preview Mode using the exact same
 * TF-IDF + Cosine Similarity algorithm and curated Indian dataset (zero errors).
 */

(function () {
  const TOKEN_KEY = "nn_auth_token";
  const USER_KEY = "nn_auth_user";
  const DEMO_KEY = "nn_demo_store_v1";

  const FALLBACK_DESTINATIONS = [
    { id: 1, name: "Charminar & Laad Bazaar", city: "Hyderabad", state: "Telangana", latitude: 17.3616, longitude: 78.4747, category: "heritage", travel_type: "cultural", budget_level: "budget", min_budget: 500, max_budget: 2000, rating: 4.8, popularity_score: 0.92, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-3.jpg", description: "Iconic four-minaret monument framed by bustling bangle lanes, perfume alleys, and Irani tea houses.", cultural_story: "As dusk settles over Old City, lanterns reflect off glass bangles inside Laad Bazaar while elders recount tales of the Qutb Shahi court where poets, diamond traders, and weavers gathered for centuries.", historical_significance: "Built in 1591 by Muhammad Quli Qutb Shah to commemorate the end of a devastating plague.", local_experience: "Sip Osmania biscuits with Irani chai at Nimrah Cafe and browse lac bangles crafted by fifth-generation artisans.", tags: "hyderabad heritage architecture bazaar food history culture chai telangana" },
    { id: 2, name: "Golconda Acoustic Fort", city: "Hyderabad", state: "Telangana", latitude: 17.3833, longitude: 78.4011, category: "heritage", travel_type: "solo", budget_level: "budget", min_budget: 600, max_budget: 2500, rating: 4.7, popularity_score: 0.85, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-4.jpg", description: "Granite hill fortress famous for its acoustic dome clap-echo, royal pavilions, and sunset skyline views.", cultural_story: "Legend holds that a hand-clap at Fateh Darwaza carried a kilometer uphill to the royal chamber—turning architecture itself into a silent sentinel of the diamond kingdom.", historical_significance: "Originally a Kakatiya mud fort before flourishing under the Qutb Shahi dynasty.", local_experience: "Walk the stepped stone ramparts before sunset and hear the acoustic echo demonstration.", tags: "hyderabad fort history acoustics sunset heritage diamonds telangana" },
    { id: 3, name: "Chowmahalla & Hidden Courtyard Walk", city: "Hyderabad", state: "Telangana", latitude: 17.3578, longitude: 78.4717, category: "culture", travel_type: "family", budget_level: "moderate", min_budget: 1200, max_budget: 3500, rating: 4.7, popularity_score: 0.58, is_hidden_gem: true, best_season: "winter", duration_hours: 2.5, image_url: "images/img-4.jpg", description: "Quiet Nizam-era palace courtyards, vintage carriage halls, and lesser-known Deccan fresco rooms.", cultural_story: "Behind tall lime-plaster walls, the Khilwat Mubarak chandelier hall preserves the ceremonial calm of the Asaf Jahi dynasty—where Belgian crystal met Deccan calligraphy.", historical_significance: "Completed in the 18th–19th centuries as the seat of the Nizams of Hyderabad.", local_experience: "Explore the clock tower gardens and pair the walk with a Bidriware metalwork workshop.", tags: "hyderabad hidden gem nizam palace architecture culture museum telangana" },
    { id: 4, name: "Raghurajpur Heritage Crafts Village", city: "Puri", state: "Odisha", latitude: 19.8833, longitude: 85.8167, category: "culture", travel_type: "cultural", budget_level: "budget", min_budget: 800, max_budget: 3000, rating: 4.9, popularity_score: 0.44, is_hidden_gem: true, best_season: "winter", duration_hours: 3, image_url: "images/img-5.jpg", description: "Living artisan village painted with mythological murals preserving Pattachitra scroll art.", cultural_story: "Grandfathers grind conch shells and natural stones into pigment while children sketch palm-leaf stories passed down unchanged for over a millennium.", historical_significance: "Birthplace of Gotipua dance—the centuries-old precursor to classical Odissi dance.", local_experience: "Watch live Pattachitra brushwork and try palm-leaf etching with an iron stylus.", tags: "odisha hidden gem art pattachitra crafts village culture heritage puri" },
    { id: 5, name: "Konark Sun Temple & Chandrabhaga", city: "Konark", state: "Odisha", latitude: 19.8876, longitude: 86.0945, category: "heritage", travel_type: "cultural", budget_level: "moderate", min_budget: 1500, max_budget: 5000, rating: 4.8, popularity_score: 0.88, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-4.jpg", description: "Monumental 13th-century stone chariot dedicated to Surya with 24 carved sundial wheels.", cultural_story: "Each wheel tells both time and human story—astronomers measured shadows across spokes while sailors used the temple as their Black Pagoda landmark.", historical_significance: "Commissioned around 1250 CE by King Narasimhadeva I of the Eastern Ganga dynasty.", local_experience: "Trace the shadow sundial with a guide and walk the quiet Chandrabhaga casuarina shore.", tags: "odisha konark temple sun chariot heritage sculpture beach history" },
    { id: 6, name: "Chilika Satapada Hidden Lagoon", city: "Puri", state: "Odisha", latitude: 19.65, longitude: 85.45, category: "nature", travel_type: "family", budget_level: "moderate", min_budget: 2000, max_budget: 5500, rating: 4.7, popularity_score: 0.52, is_hidden_gem: true, best_season: "winter", duration_hours: 3, image_url: "images/category-3.jpg", description: "Asia's largest brackish lagoon sheltering rare Irrawaddy dolphins and migratory bird islands.", cultural_story: "Fisherfolk still read wind ripples across the lagoon to guide wooden boats past reed beds where dolphins surface alongside flocks of flamingos.", historical_significance: "Connected maritime Odisha to Southeast Asian spice routes for centuries.", local_experience: "Take a morning boat ride from Satapada and spot migratory cranes near Nalabana.", tags: "odisha hidden gem lake lagoon dolphins nature boating eco tourism" },
    { id: 7, name: "Gandikota Gorge & Forgotten Fort", city: "Kadapa", state: "Andhra Pradesh", latitude: 14.8152, longitude: 78.2856, category: "adventure", travel_type: "adventure", budget_level: "budget", min_budget: 1200, max_budget: 4000, rating: 4.8, popularity_score: 0.48, is_hidden_gem: true, best_season: "winter", duration_hours: 3, image_url: "images/category-2.jpg", description: "Dramatic red-granite canyon carved by the Pennar River, crowned by a secluded 13th-century fort.", cultural_story: "Known as the Grand Canyon of India, Gandikota sleeps quietly above emerald river bends where watchmen once spotted armies miles across the gorge.", historical_significance: "Ruled by the Pemmasani Nayakas of Vijayanagara fame.", local_experience: "Hike the viewpoint rim at sunrise and pair with the neighboring Belum caves.", tags: "andhra hidden gem canyon gorge fort adventure sunrise nature hiking" },
    { id: 8, name: "Araku Valley & Tribal Coffee Trails", city: "Visakhapatnam", state: "Andhra Pradesh", latitude: 18.3273, longitude: 82.8775, category: "nature", travel_type: "family", budget_level: "moderate", min_budget: 2500, max_budget: 6500, rating: 4.7, popularity_score: 0.61, is_hidden_gem: true, best_season: "monsoon", duration_hours: 3, image_url: "images/img-6.jpg", description: "Mist-wrapped Eastern Ghats valley home to organic shade-grown coffee and Dhimsa tribal heritage.", cultural_story: "Over morning hearth fires, tribal growers roast red coffee cherries harvested beneath silver oak canopies and celebrate seasons with the circular Dhimsa dance.", historical_significance: "Preserves centuries-old Eastern Ghats agrarian traditions near Borra Caves.", local_experience: "Learn bean-to-cup roasting at a cooperative estate and sample bamboo chicken.", tags: "andhra hidden gem hills valley coffee tribal culture nature eco monsoon" },
    { id: 9, name: "Lepakshi Hanging Pillar Temple", city: "Anantapur", state: "Andhra Pradesh", latitude: 13.8037, longitude: 77.6095, category: "heritage", travel_type: "cultural", budget_level: "budget", min_budget: 800, max_budget: 2500, rating: 4.8, popularity_score: 0.49, is_hidden_gem: true, best_season: "winter", duration_hours: 2.5, image_url: "images/img-3.jpg", description: "Vijayanagara stone carving masterwork featuring a gravity-defying hanging pillar and monolithic Nandi.", cultural_story: "Craftsmen pass a thin cloth beneath the suspended granite column while reciting the legend of Jatayu, the sacred eagle.", historical_significance: "Built in the 16th century with India's finest natural-pigment ceiling murals.", local_experience: "Inspect the floating pillar illusion and meet nearby handloom silk weavers.", tags: "andhra hidden gem temple vijayanagara architecture murals history culture" },
    { id: 10, name: "Old Manali & Vashisht Pine Trails", city: "Manali", state: "Himachal Pradesh", latitude: 32.2575, longitude: 77.1856, category: "adventure", travel_type: "adventure", budget_level: "moderate", min_budget: 5999, max_budget: 8999, rating: 4.7, popularity_score: 0.89, is_hidden_gem: false, best_season: "summer", duration_hours: 3, image_url: "images/img-1.jpg", description: "Cedar-scented mountain hamlet blending wooden pagoda temples, hot springs, and Himalayan trails.", cultural_story: "Kullu elders weave stories of sage Vashisht and forest deities into every carved deodar beam overlooking the Beas River.", historical_significance: "Historic stop along the ancient trans-Himalayan trade trail to Ladakh.", local_experience: "Hike to Jogini Waterfall and soak in Vashisht village sulfur springs.", tags: "manali himachal mountains snow adventure trekking pine nature summer" },
    { id: 11, name: "Fontainhas Latin Quarter & Baga", city: "Panaji", state: "Goa", latitude: 15.4989, longitude: 73.835, category: "beach", travel_type: "leisure", budget_level: "luxury", min_budget: 7999, max_budget: 12999, rating: 4.7, popularity_score: 0.9, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-2.jpg", description: "Vibrant Indo-Portuguese lanes, hand-painted azulejo tiles, and golden Arabian Sea beaches.", cultural_story: "At golden hour, balconies dressed in ochre and indigo come alive with Konkani guitar melodies and wood-fired poee bread.", historical_significance: "Established in the early 1800s as Goa's oldest Latin quarter.", local_experience: "Stroll past St. Sebastian Chapel and taste traditional bebinca from a family bakery.", tags: "goa beach nightlife culture heritage portuguese coastal food leisure" },
    { id: 12, name: "Mehrauli Archaeological Park", city: "New Delhi", state: "Delhi", latitude: 28.5219, longitude: 77.1835, category: "heritage", travel_type: "solo", budget_level: "budget", min_budget: 2999, max_budget: 8999, rating: 4.6, popularity_score: 0.55, is_hidden_gem: true, best_season: "winter", duration_hours: 3, image_url: "images/img-3.jpg", description: "Over 100 layered medieval monuments, quiet stepwells, and Sufi tombs beside Qutub Minar.", cultural_story: "Few visitors step past the main tower to find Rajon ki Baoli's cool sandstone steps where medieval travelers swapped verses.", historical_significance: "Delhi's oldest continuously inhabited area spanning Sultanate and Mughal eras.", local_experience: "Descend the three-tiered baoli stepwell and sketch Jamali Kamali Mosque.", tags: "delhi hidden gem heritage stepwell history architecture solo peaceful" },
    { id: 13, name: "Bundi Stepwells & Painted Havelis", city: "Bundi", state: "Rajasthan", latitude: 25.4305, longitude: 75.6499, category: "heritage", travel_type: "cultural", budget_level: "moderate", min_budget: 4500, max_budget: 9500, rating: 4.8, popularity_score: 0.41, is_hidden_gem: true, best_season: "winter", duration_hours: 3, image_url: "images/img-4.jpg", description: "Blue-walled Hadoti town dotted with 50 ornate stepwells and frescoed palaces away from crowds.", cultural_story: "Every monsoon, ancient baolis mirror cobalt doorways and miniature paintings crafted by Bundi school artists.", historical_significance: "Founded in the 14th century by the Hada Chauhans; inspired Rudyard Kipling.", local_experience: "Explore Raniji ki Baori's carved elephants and meet miniature-painting families.", tags: "rajasthan hidden gem stepwell fort murals blue city culture heritage" },
    { id: 14, name: "Jaipur Pink City Heritage Trail", city: "Jaipur", state: "Rajasthan", latitude: 26.9239, longitude: 75.8267, category: "heritage", travel_type: "family", budget_level: "luxury", min_budget: 11999, max_budget: 15999, rating: 4.8, popularity_score: 0.93, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-4.jpg", description: "Palace of Winds, royal observatories, desert forts, colorful bazaars, and Rajasthani folk traditions.", cultural_story: "Behind the 953 honeycomb windows of Hawa Mahal, royal women once watched street processions coolly fanned by desert breezes.", historical_significance: "Founded in 1727 using Vastu Shastra geometry as India's first planned medieval capital.", local_experience: "Walk Johari block-printing lanes and enjoy dal baati churma with live puppet storytelling.", tags: "jaipur rajasthan palace fort heritage pink city bazaar family luxury" },
    { id: 15, name: "Alleppey Quiet Backwaters & Kuttanad", city: "Alappuzha", state: "Kerala", latitude: 9.4981, longitude: 76.3388, category: "nature", travel_type: "family", budget_level: "moderate", min_budget: 4999, max_budget: 9999, rating: 4.9, popularity_score: 0.87, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-5.jpg", description: "Palm-fringed emerald canals, houseboat stays, spice gardens, and villages below sea level.", cultural_story: "Boatmen sing rhythmic Vallam Kali oarsman verses as dusk lights oil lamps along dikes separating lagoons from emerald paddies.", historical_significance: "Kuttanad's below-sea-level farming ecosystem is recognized globally as a heritage marvel.", local_experience: "Glide in a country canoe at sunrise and taste sadya served on fresh banana leaves.", tags: "kerala backwaters houseboat nature canoeing greenery food family eco" },
    { id: 16, name: "Darjeeling Tea Gardens & Toy Train", city: "Darjeeling", state: "West Bengal", latitude: 27.041, longitude: 88.2663, category: "nature", travel_type: "leisure", budget_level: "luxury", min_budget: 20000, max_budget: 25000, rating: 4.8, popularity_score: 0.84, is_hidden_gem: false, best_season: "summer", duration_hours: 3, image_url: "images/img-6.jpg", description: "Misty Himalayan tea estates, UNESCO Toy Train, Tiger Hill sunrises, and Tibetan monasteries.", cultural_story: "At dawn, steam-engine whistles echo across slopes where tea pluckers hum Lepcha and Nepali folk songs above valley clouds.", historical_significance: "Inaugurated in 1881, conquering steep Himalayan loops via ingenious Z-reverses.", local_experience: "Catch first light on Kanchenjunga and tour a heritage first-flush tea factory.", tags: "darjeeling hills mountains tea train sunrise nature leisure bengal" },
    { id: 17, name: "Hampi Bouldered Ruins & Anegundi", city: "Hampi", state: "Karnataka", latitude: 15.335, longitude: 76.46, category: "heritage", travel_type: "solo", budget_level: "budget", min_budget: 3000, max_budget: 7500, rating: 4.9, popularity_score: 0.74, is_hidden_gem: false, best_season: "winter", duration_hours: 3, image_url: "images/img-3.jpg", description: "Surreal granite boulder landscape hiding stone chariots, musical pillars, and serene Anegundi.", cultural_story: "When temple musicians tap Vijayanagara's carved stone pillars, each column rings with a distinct musical note echoing the golden capital.", historical_significance: "Once the wealthiest city of 16th-century South India spanning 4,000+ hectares.", local_experience: "Cross the Tungabhadra in a woven coracle boat and watch sunset from Matanga Hill.", tags: "hampi karnataka unesco heritage ruins temple history boulder adventure" },
    { id: 18, name: "Ziro Valley & Apatani Heritage", city: "Ziro", state: "Arunachal Pradesh", latitude: 27.5449, longitude: 93.8196, category: "culture", travel_type: "adventure", budget_level: "moderate", min_budget: 8500, max_budget: 14500, rating: 4.8, popularity_score: 0.36, is_hidden_gem: true, best_season: "summer", duration_hours: 3, image_url: "images/category-1.jpg", description: "Hidden bamboo-and-pine highland valley celebrated for sustainable rice-fish farming and Apatani culture.", cultural_story: "Elders weave songs about forest spirits and harvest cycles while bamboo aqueducts softly irrigate emerald terraces without machinery.", historical_significance: "Renowned by ecologists for centuries of zero-waste integrated agriculture.", local_experience: "Cycle between Hong and Hari villages and taste smoked bamboo-shoot delicacies.", tags: "ziro arunachal hidden gem valley tribal culture nature sustainable adventure" }
  ];

  let backendLive = null;

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function sanitizeHtml(raw) {
    const temp = document.createElement("div");
    temp.innerHTML = String(raw || "");
    temp.querySelectorAll("script, style, iframe, object, embed").forEach((el) => el.remove());
    temp.querySelectorAll("*").forEach((el) => {
      Array.from(el.attributes).forEach((attr) => {
        if (/^on/i.test(attr.name) || (attr.name === "href" && /^\s*javascript:/i.test(attr.value))) {
          el.removeAttribute(attr.name);
        }
      });
    });
    return temp.innerHTML;
  }

  function showToast(message, isError) {
    let stack = document.querySelector(".toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "toast-stack";
      document.body.appendChild(stack);
    }
    const el = document.createElement("div");
    el.className = "toast" + (isError ? " error" : "");
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => el.remove(), 3600);
  }

  function getToken() { return localStorage.getItem(TOKEN_KEY) || ""; }
  function getUser() {
    try { return JSON.parse(localStorage.getItem(USER_KEY) || "null"); } catch (_) { return null; }
  }
  function setSession(token, user) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function getDemoStore() {
    try {
      const existing = JSON.parse(localStorage.getItem(DEMO_KEY) || "null");
      if (existing && Array.isArray(existing.destinations)) return existing;
    } catch (_) {}
    const fresh = {
      destinations: FALLBACK_DESTINATIONS.slice(),
      tours: [
        { id: 1, location: "Heritage Walk, Hyderabad Old City", user_name: "M A Raouf Farooqui", user_email: "raouf@example.com", guide_name: "Zubair", status: "Booked", created_at: "2026-04-18 06:11:41" },
        { id: 2, location: "Charminar & Chowmahalla Trail, Hyderabad", user_name: "Alice Smith", user_email: "alice@example.com", guide_name: "Zubair", status: "Completed", created_at: "2026-04-17 09:20:00" },
        { id: 3, location: "Raghurajpur Crafts Walk, Odisha", user_name: "Alice Smith", user_email: "alice@example.com", guide_name: "Satya", status: "Completed", created_at: "2026-04-16 11:05:00" },
        { id: 4, location: "Gandikota Canyon Dawn Trail, Andhra Pradesh", user_name: "Bob Jones", user_email: "bob@example.com", guide_name: "Mujeeb", status: "Booked", created_at: "2026-04-15 05:30:00" },
        { id: 5, location: "Bundi Stepwells Exploration, Rajasthan", user_name: "Bob Jones", user_email: "bob@example.com", guide_name: "Vighnesh", status: "Pending", created_at: "2026-04-14 14:40:00" }
      ],
      contacts: [],
      users: [
        { id: 1, name: "Admin", email: "admin@nativenarrative.com", role: "admin", interests: "heritage,culture", budget_level: "moderate", travel_type: "cultural" },
        { id: 2, name: "Satya", email: "satya@tour.com", role: "guide", interests: "culture,heritage,nature", budget_level: "budget", travel_type: "cultural" },
        { id: 3, name: "Vighnesh", email: "vighnesh@tour.com", role: "guide", interests: "adventure,heritage", budget_level: "moderate", travel_type: "adventure" },
        { id: 4, name: "Mujeeb", email: "mujeeb@tour.com", role: "guide", interests: "adventure,nature,heritage", budget_level: "budget", travel_type: "adventure" },
        { id: 5, name: "Zubair", email: "zubair@tour.com", role: "guide", interests: "heritage,culture,food", budget_level: "budget", travel_type: "cultural" },
        { id: 6, name: "Alice Smith", email: "alice@example.com", role: "user", interests: "heritage,culture", budget_level: "moderate", travel_type: "cultural" },
        { id: 7, name: "Bob Jones", email: "bob@example.com", role: "user", interests: "adventure,nature", budget_level: "budget", travel_type: "adventure" },
        { id: 8, name: "M A Raouf Farooqui", email: "raouf@example.com", role: "user", interests: "heritage,nature,culture", budget_level: "moderate", travel_type: "cultural" }
      ],
      feedback: []
    };
    localStorage.setItem(DEMO_KEY, JSON.stringify(fresh));
    return fresh;
  }

  function saveDemoStore(store) {
    localStorage.setItem(DEMO_KEY, JSON.stringify(store));
  }

  async function detectBackend() {
    if (backendLive !== null) return backendLive;
    if (location.protocol === "file:") {
      backendLive = false;
      return false;
    }
    try {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 900);
      const res = await fetch("/api/health", { signal: ctrl.signal });
      clearTimeout(timer);
      if (res.ok && (res.headers.get("content-type") || "").includes("application/json")) {
        const info = await res.json().catch(() => ({}));
        backendLive = info.status === "ok";
      } else {
        backendLive = false;
      }
    } catch (_) {
      backendLive = false;
    }
    return backendLive;
  }

  async function request(path, options = {}) {
    const live = await detectBackend();
    if (!live) throw Object.assign(new Error("BACKEND_OFFLINE"), { offline: true });

    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    const token = getToken();
    if (token) headers.Authorization = "Bearer " + token;

    const res = await fetch(path, Object.assign({}, options, { headers }));
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  // Pure JS TF-IDF + Cosine Similarity (mirrors recommender.py exactly for static preview)
  function tokenize(text) {
    const stop = new Set(["a","an","and","are","as","at","for","from","in","is","of","on","or","the","to","with","near","me","india","best","trip","tour","visit"]);
    return String(text || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((t) => t.length > 1 && !stop.has(t));
  }

  function haversineKm(lat1, lon1, lat2, lon2) {
    const R = 6371;
    const dLat = ((lat2 - lat1) * Math.PI) / 180;
    const dLon = ((lon2 - lon1) * Math.PI) / 180;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos((lat1 * Math.PI) / 180) * Math.cos((lat2 * Math.PI) / 180) * Math.sin(dLon / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(Math.max(0, 1 - a)));
  }

  function recommendLocal(params) {
    const store = getDemoStore();
    const docs = store.destinations;
    const df = {};
    const docTokens = docs.map((d) => {
      const toks = tokenize(`${d.name} ${d.city} ${d.state} ${d.category} ${d.category} ${d.travel_type} ${d.budget_level} ${d.best_season} ${d.tags} ${d.description} ${d.cultural_story} ${d.is_hidden_gem ? "hidden gem offbeat" : "popular"}`);
      new Set(toks).forEach((t) => { df[t] = (df[t] || 0) + 1; });
      return { id: d.id, toks };
    });
    const idf = {};
    Object.keys(df).forEach((t) => { idf[t] = Math.log((1 + docs.length) / (1 + df[t])) + 1; });
    const vecs = {};
    docTokens.forEach(({ id, toks }) => {
      const cnt = {};
      toks.forEach((t) => { cnt[t] = (cnt[t] || 0) + 1; });
      const v = {};
      Object.keys(cnt).forEach((t) => { v[t] = (cnt[t] / (toks.length || 1)) * idf[t]; });
      vecs[id] = v;
    });

    const interests = Array.isArray(params.interests) ? params.interests : [];
    const qToks = tokenize(`${params.query || ""} ${interests.join(" ")} ${params.budget_level || ""} ${params.travel_type || ""} ${params.season || ""} ${params.location || ""} ${params.prefer_hidden_gems ? "hidden gem" : ""}`);
    const qCnt = {};
    qToks.forEach((t) => { qCnt[t] = (qCnt[t] || 0) + 1; });
    const qVec = {};
    Object.keys(qCnt).forEach((t) => { qVec[t] = (qCnt[t] / (qToks.length || 1)) * (idf[t] || 1); });

    const cosSim = (a, b) => {
      let dot = 0, ma = 0, mb = 0;
      Object.keys(a).forEach((k) => { ma += a[k] * a[k]; if (b[k]) dot += a[k] * b[k]; });
      Object.keys(b).forEach((k) => { mb += b[k] * b[k]; });
      return ma && mb ? dot / (Math.sqrt(ma) * Math.sqrt(mb)) : 0;
    };

    const budgetOrder = { budget: 0, moderate: 1, luxury: 2 };
    const hasGps = typeof params.latitude === "number" && typeof params.longitude === "number";
    const locNorm = String(params.location || "").trim().toLowerCase();

    return docs.map((d) => {
      const sim = qToks.length ? cosSim(qVec, vecs[d.id] || {}) : 0.5;
      const reasons = [];
      let iScore = 0.5;
      if (interests.length) {
        const hits = interests.filter((i) => d.category.includes(i) || d.tags.includes(i)).length;
        iScore = hits / interests.length;
        if (hits) reasons.push(`Matches ${d.category} interest`);
      }
      let tScore = 0.5;
      if (params.travel_type) {
        tScore = d.travel_type === params.travel_type ? 1 : (d.tags.includes(params.travel_type) ? 0.75 : 0.25);
        if (d.travel_type === params.travel_type) reasons.push(`Ideal for ${params.travel_type}`);
      }
      let bScore = 0.6;
      if (params.budget_level && budgetOrder[params.budget_level] !== undefined) {
        const diff = Math.abs(budgetOrder[params.budget_level] - budgetOrder[d.budget_level]);
        bScore = diff === 0 ? 1 : diff === 1 ? 0.65 : 0.2;
        if (diff === 0) reasons.push(`${d.budget_level} budget fit`);
      }
      const sScore = params.season ? (params.season === d.best_season ? 1 : 0.4) : 0.6;
      let lScore = 0.5, distance_km = null;
      if (hasGps) {
        distance_km = Math.round(haversineKm(params.latitude, params.longitude, d.latitude, d.longitude) * 10) / 10;
        lScore = Math.max(0.1, 1 - Math.min(distance_km, 2000) / 2000);
        if (distance_km <= 350) reasons.push(`Nearby (${Math.round(distance_km)} km)`);
      } else if (locNorm) {
        const hay = `${d.city} ${d.state} ${d.name}`.toLowerCase();
        lScore = hay.includes(locNorm) ? 1 : 0.35;
        if (hay.includes(locNorm)) reasons.push(`In ${d.state}`);
      }
      const gemBonus = params.prefer_hidden_gems && d.is_hidden_gem ? 0.14 : (d.is_hidden_gem ? 0.04 : 0);
      if (d.is_hidden_gem) reasons.push("Hidden Cultural Gem");
      const raw = sim * 0.30 + iScore * 0.22 + bScore * 0.12 + tScore * 0.10 + sScore * 0.06 + lScore * 0.12 + (d.rating / 5) * 0.08 + gemBonus;
      return Object.assign({}, d, {
        cosine_similarity: Math.round(sim * 10000) / 10000,
        match_score: Math.round(Math.min(99, Math.max(15, raw * 100)) * 10) / 10,
        distance_km,
        reason_tags: reasons.slice(0, 4)
      });
    }).sort((a, b) => b.match_score - a.match_score).slice(0, params.top_k || 6);
  }

  function generateLocalTour(location) {
    const loc = String(location || "").trim();
    const low = loc.toLowerCase();
    let guide = "Vighnesh";
    if (/odisha|odissa|puri|konark|chilika/.test(low)) guide = "Satya";
    else if (/hyderabad|telangana|charminar|golconda/.test(low)) guide = "Zubair";
    else if (/andhra|araku|vizag|visakhapatnam|gandikota|lepakshi/.test(low)) guide = "Mujeeb";

    const store = getDemoStore();
    const matched = store.destinations.filter((d) =>
      `${d.name} ${d.city} ${d.state} ${d.tags}`.toLowerCase().includes(low) ||
      low.includes(d.city.toLowerCase()) ||
      low.includes(d.state.toLowerCase())
    );
    const slots = ["0:00 – 0:50 (50 mins)", "1:00 – 1:50 (50 mins)", "2:00 – 2:45 (45 mins)"];
    let waypoints, html;

    if (matched.length) {
      const spots = matched.slice(0, 3);
      waypoints = spots.map((s, idx) => ({ name: s.name, lat: s.latitude, lng: s.longitude, order: idx + 1 }));
      html = `<h3>Your 2.5-Hour Cultural Mini-Tour: ${escapeHtml(loc)}</h3>
        <p>Welcome! Verified local storyteller <strong>${escapeHtml(guide)}</strong> has prepared this authentic heritage trail.</p>
        <ol>${spots.map((s, i) => `<li><strong>${escapeHtml(s.name)}</strong>${s.is_hidden_gem ? " <em>(Hidden Gem)</em>" : ""} — <span>${slots[i]}</span><p>${escapeHtml(s.cultural_story)}</p><p><strong>Local Tip:</strong> ${escapeHtml(s.local_experience)}</p></li>`).join("")}</ol>
        <h3>Walking &amp; Transit Notes</h3>
        <ul><li>Short walks or local auto rides link each stop comfortably within 2 hours 45 minutes.</li><li><strong>${escapeHtml(guide)}</strong> shares oral histories and introduces local artisans along the route.</li></ul>`;
    } else {
      waypoints = [
        { name: `${loc} Heritage Quarter`, lat: 17.3616, lng: 78.4747, order: 1 },
        { name: `${loc} Artisan Bazaar`, lat: 17.3696, lng: 78.4857, order: 2 },
        { name: `${loc} Cultural Overlook`, lat: 17.3556, lng: 78.4887, order: 3 }
      ];
      html = `<h3>Your 2.5-Hour Cultural Mini-Tour: ${escapeHtml(loc)}</h3>
        <p>Welcome! Your assigned local guide <strong>${escapeHtml(guide)}</strong> will lead this storytelling-first route under 3 hours.</p>
        <ol>
          <li><strong>${escapeHtml(loc)} Heritage Quarter</strong> — <span>${slots[0]}</span><p>Start with historic courtyards, architecture, and local folklore.</p></li>
          <li><strong>${escapeHtml(loc)} Artisan Bazaar</strong> — <span>${slots[1]}</span><p>Sample regional snacks and meet neighborhood craftspeople.</p></li>
          <li><strong>${escapeHtml(loc)} Cultural Overlook</strong> — <span>${slots[2]}</span><p>Conclude away from crowds with panoramic views and oral histories.</p></li>
        </ol>`;
    }

    const tourId = Date.now();
    const user = getUser();
    store.tours.unshift({
      id: tourId,
      location: loc,
      user_name: user ? user.name : "Guest Traveler",
      user_email: user ? user.email : "guest@example.com",
      guide_name: guide,
      status: "Pending",
      created_at: new Date().toISOString().slice(0, 19).replace("T", " ")
    });
    saveDemoStore(store);
    return { tour_id: tourId, location: loc, guideAssigned: guide, html, waypoints, source: "preview-story-engine" };
  }

  function renderModeBanner() {
    detectBackend().then((live) => {
      if (document.querySelector(".mode-banner")) return;
      if (!document.querySelector("header.header")) return;
      const bar = document.createElement("div");
      bar.className = "mode-banner" + (live ? " live" : "");
      bar.innerHTML = `<span class="dot"></span><span>${live ? "Live Flask + SQLite Backend" : "Interactive Preview Mode (run start.bat for Flask backend)"}</span><button aria-label="Dismiss">&times;</button>`;
      bar.querySelector("button").addEventListener("click", () => bar.remove());
      document.body.appendChild(bar);
    });
  }

  window.NN = {
    escapeHtml,
    sanitizeHtml,
    showToast,
    getToken,
    getUser,
    setSession,
    clearSession,
    getDemoStore,
    saveDemoStore,
    detectBackend,
    request,
    recommendLocal,
    generateLocalTour,
    renderModeBanner,
  };
})();
