# 富士山公開実地形サンプルの出典（2026-12-18 JST）
- SRTM radar DEM, NASA/NGA, USGS EROS Archive; GeoVista example data mirror, Bill Little.
- GeoVista documentation identifies USGS EROS SRTM (2000-02-11–22): https://geovista.readthedocs.io/en/latest/generated/gallery/scalar_data/from_tiff__dem.html
- USGS EROS data citation/public-domain guidance: https://www.usgs.gov/centers/eros/data-citation/
- USGS SRTM dataset: https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1
- Source file (one public dataset artifact, not map tile scraping): https://github.com/bjlittle/geovista-data/blob/4a7f7a14bcff8b3bc67863fa815abc159fca6959/assets/rasters/fuji_dem.tif.bz2
- Source Git blob e33e1a26a46a7fc0959902b7eb21d8e09887c81e; compressed SHA256 2e51a278e62304d671e15be8f6cdbea0cb7d477643b97b95c4d4706fa58b4f0a; 1,267,173 bytes.
- GeoTIFF WGS84 EPSG:4326, PixelIsArea, 1 arc-second, 1712×1425, signed 16-bit metres. No raw DEM redistribution. The derived tiles use bilateral linear interpolation, actual contours, hillshade, JPEG, Web Mercator XYZ. No roads, trails, watercourse or geographic safety claims. The sample is public summit terrain, unrelated to user observations. Position overlays are fictional; simulated GPS altitude is not DEM elevation.
- USGS data citation guidance identifies federal EROS data as generally public domain; the example is described as USGS SRTM and the mirror's repository license allows reuse subject to BSD conditions. Include the original license below; credit USGS/NASA/NGA and GeoVista. The sample uses only EROS-derived height, no third-party map imagery. Exact SRTM product revision not stated by sample documentation.
- Original repository license: https://github.com/bjlittle/geovista-data/blob/4a7f7a14bcff8b3bc67863fa815abc159fca6959/LICENSE

BSD 3-Clause License

Copyright (c) 2021, Bill Little
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
