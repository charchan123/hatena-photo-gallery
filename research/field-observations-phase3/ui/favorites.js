// Photo selection remains owned by gallery.js. Only the separate species key is writable.
(function (root) {
  "use strict";
  const PHOTO_KEY = "lg_favorites";
  const KEY = root.NAV_DATA?.source==="real" ? "kinoko_field_live_favorites_v1" : "kinoko_field_favorites_v1";
  const PORTAL = "https://charchan123.github.io/hatena-photo-gallery/portal-data.json";
  function object(raw) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
    } catch {}
    return {};
  }
  function readOverrides(raw, ids) {
    const doc = object(raw);
    if (doc.version !== 1) return new Map();
    return new Map(Object.entries(object(JSON.stringify(doc.species))).filter(([id,value]) =>
      ids.has(id) && (value === "include" || value === "exclude")));
  }
  const encode = overrides => JSON.stringify({version:1,species:Object.fromEntries(overrides)});
  function normalized(src) {
    if (typeof src !== "string" || !/^https:\/\/[^\s]+$/.test(src)) return "";
    return src.replace(/\?.*$/, "");
  }
  function photoIndex(portal, species) {
    const index = new Map();
    if (portal?.version !== 1 || portal.production?.cutover_active !== true ||
        !Array.isArray(portal.observations) || !Array.isArray(portal.subjects)) return index;
    const chosen = new Map(species.map(kind => [kind.id,kind.name]));
    const subjects = new Map(portal.subjects.map(row => [row.gallery_name,row]));
    const counts = new Map(), occurrenceCounts = new Map();
    for (const photo of portal.observations) {
      const src = normalized(photo.src);
      counts.set(src,(counts.get(src) || 0)+1);
      occurrenceCounts.set(photo.observation_id,(occurrenceCounts.get(photo.observation_id) || 0)+1);
    }
    for (const photo of portal.observations) {
      const src = normalized(photo.src), name = photo.gallery_name, id = photo.mushroom_master_id;
      const subject = subjects.get(name), c = photo.classification;
      if (!src || counts.get(src) !== 1 || typeof photo.observation_id !== "string" ||
          !photo.observation_id || occurrenceCounts.get(photo.observation_id) !== 1 ||
          photo.retired || photo.deleted || photo.multi_subject || photo.favorite_eligible === false ||
          !id || chosen.get(id)!==name || subject?.mushroom_master_id!==id ||
          subject.taxonomy?.subject_type!=="mushroom" || subject.taxonomy.canonical_name!==name ||
          c?.status!=="confirmed_named_mushroom" || c.subject_type!=="mushroom" ||
          c.subject_state_status!=="accepted_subject" || c.taxonomy_match_type!=="canonical_exact" ||
          c.taxonomy_canonical_name!==name) continue;
      index.set(src,id);
    }
    return index;
  }
  function automatic(raw,index) {
    const result = new Set();
    for (const [src,value] of Object.entries(object(raw))) {
      const id = index.get(normalized(src));
      if (id && value===true) result.add(id);
    }
    return result;
  }
  function active(id,overrides,auto) {
    return overrides.has(id) ? overrides.get(id)==="include" : auto.has(id);
  }
  function createStore(getStorage, ids) {
    let overrides=new Map(), persistent=true;
    function refresh() {
      if (!persistent) return;
      try { overrides=readOverrides(getStorage().getItem(KEY),ids); }
      catch { persistent=false; }
    }
    function photos() {
      try { return getStorage().getItem(PHOTO_KEY); } catch { return null; }
    }
    function set(id,value) {
      if (!ids.has(id) || ![null,"include","exclude"].includes(value)) return;
      refresh();
      if (value===null) overrides.delete(id); else overrides.set(id,value);
      if (persistent) {
        try { getStorage().setItem(KEY,encode(overrides)); }
        catch { persistent=false; }
      }
    }
    return {refresh,photos,set,get overrides(){return overrides;},get persistent(){return persistent;}};
  }
  const api={PHOTO_KEY,KEY,PORTAL,readOverrides,normalized,photoIndex,automatic,active,createStore};
  if (typeof module !== "undefined") module.exports=api; else root.NavFavorites=api;
})(globalThis);
