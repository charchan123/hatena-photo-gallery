set -e
test "$(stat -c%s chubu.osm.pbf)" -eq 526620795
echo "2712ffedf310128ce7098f2a09a31de507e4cdd2504cea20ad89e9e9471868ed  chubu.osm.pbf" | sha256sum -c -
ogr2ogr --config OSM_MAX_TMPFILE_SIZE 500 -f GPKG -spat 138.515625 35.31737 138.77930 35.532226 -clipsrc 138.515625 35.31737 138.77930 35.532226 filtered.gpkg chubu.osm.pbf points lines multipolygons
for lyr in lines multipolygons points; do
 case "$lyr" in 
 lines) query="highway is not null OR waterway is not null";;
 points) query="(place is not null OR other_tags like '%=>\"peak\"%') and name is not null";;
 multipolygons) query="landuse = 'forest' or \"natural\" in ('water','wood','scrub','grassland')";;
 esac
 ogr2ogr -f GeoJSON -lco COORDINATE_PRECISION=6 -where "$query" "$lyr.geojson" filtered.gpkg "$lyr"
done
