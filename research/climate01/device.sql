PRAGMA foreign_keys=ON;
-- Local-only conceptual schema, never attached to the public database.
CREATE TABLE expedition(trip_id TEXT PRIMARY KEY,start_utc TEXT,end_utc TEXT,tz TEXT NOT NULL,duration_search_seconds INTEGER CHECK(duration_search_seconds>=0),protocol TEXT,observer_group TEXT);
CREATE TABLE finding(local_id TEXT PRIMARY KEY,trip_id REFERENCES expedition NOT NULL,species_id TEXT,seen_utc TEXT,time_precision TEXT,identification_grade TEXT,site_cipher BLOB,accuracy_m REAL,alt_m REAL,alt_error_m REAL,revision INTEGER NOT NULL);
CREATE TABLE photo(photo_id TEXT PRIMARY KEY,asset_ref_cipher BLOB NOT NULL,captured_at TEXT,offset_minutes INTEGER,precision TEXT,kind TEXT NOT NULL);
CREATE TABLE association(local_id REFERENCES finding,photo_id REFERENCES photo,decision TEXT CHECK(decision IN ('candidate','confirmed','rejected')),revision INTEGER,PRIMARY KEY(local_id,photo_id,revision));
CREATE TABLE diary(entry_id TEXT PRIMARY KEY,trip_id REFERENCES expedition,body_cipher BLOB,updated_utc TEXT);
CREATE TABLE effort(trip_id REFERENCES expedition,species_id TEXT,looked INTEGER CHECK(looked IN (0,1)),seen INTEGER CHECK(seen IN (0,1)),photographed INTEGER CHECK(photographed IN (0,1)),published INTEGER CHECK(published IN (0,1)),designed_survey INTEGER CHECK(designed_survey IN (0,1)),CHECK(seen IS NOT 0 OR looked IS 1),PRIMARY KEY(trip_id,species_id));
CREATE TABLE local_link(local_id REFERENCES finding,bundle_version TEXT,source_ref TEXT,algorithm TEXT,distance_km REAL,dz_m REAL,quality TEXT,PRIMARY KEY(local_id,bundle_version,source_ref));
CREATE TABLE change_log(object_id TEXT,revision INTEGER,at_utc TEXT,operation TEXT,previous_revision INTEGER,reason TEXT,PRIMARY KEY(object_id,revision));
