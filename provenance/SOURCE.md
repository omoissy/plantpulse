# NASA C-MAPSS source record

PlantPulse uses the Turbofan Engine Degradation Simulation Data Set produced with the
Commercial Modular Aero-Propulsion System Simulation (C-MAPSS) and released by the
NASA Ames Prognostics Center of Excellence.

## Citation

Saxena, A. and Goebel, K. (2008). Turbofan Engine Degradation Simulation Data Set.
NASA Ames Prognostics Data Repository. NASA Ames Research Center, Moffett Field, CA.

Saxena, A., Goebel, K., Simon, D., and Eklund, N. (2008). Damage Propagation Modeling
for Aircraft Engine Run-to-Failure Simulation. Proceedings of the 1st International
Conference on Prognostics and Health Management (PHM08), Denver, CO.

## Where the bytes come from

| Role | URL |
| --- | --- |
| Catalog | https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data |
| Primary download | https://data.nasa.gov/docs/legacy/CMAPSSData.zip |
| Fallback mirror | https://zenodo.org/records/15346912 (DOI 10.5281/zenodo.15346912) |

The loader tries the NASA Open Data Portal URL first and the Zenodo mirror second.
Either file must match the pinned digest below. The Zenodo record publishes MD5
`79a22f36e80606c69d0e9e4da5bb2b7a`, which matches this pin.

```
sha256  74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f
md5     79a22f36e80606c69d0e9e4da5bb2b7a
```

Per-file SHA-256 digests of the text members are in `cmapss_files.sha256` and in
`seeds/expected_cmapss_files.csv`. `make data` checks the zip and every text file
before it loads DuckDB. `dbt build` checks the loaded hashes against the seed.

The zip also contains `Damage Propagation Modeling.pdf`. That file is the conference
paper. The loader does not extract it into the warehouse and this repository does
not redistribute it.

## License

The NASA Open Data Portal record is public and does not name an SPDX license.
NASA is a United States government agency. Under 17 U.S.C. § 105, copyright
protection is not available for a work of the United States Government. PlantPulse
does not claim copyright in the dataset. The zip is downloaded at build time and
is not committed. Code, the synthetic SaaS generator, and these notes are under
the MIT license in `LICENSE`, copyright omoissy.

## What the files actually contain

Each train and test file has 26 whitespace-separated columns and no header:

1. unit number
2. time, in cycles
3. operational setting 1
4. operational setting 2
5. operational setting 3
6. through 26. sensor measurements 1 through 21

The readme inside the zip says column 26 is "sensor measurement 26". The files
have 26 columns, and columns 6 through 26 are 21 sensors. PlantPulse follows the
file, not that line of the readme. The conventional channel names (T2, T24, and
the rest) are documented in `docs/sensors.md`. They are not headers in the file.

The same readme says FD004 has 248 training trajectories and 249 test trajectories.
The files in the pinned zip have 249 training unit ids and 248 test unit ids, and
`RUL_FD004.txt` has 248 rows. Marts and tests use the files.

Row counts pinned from this zip:

| File | Rows | Units |
| --- | ---: | ---: |
| train_FD001.txt | 20631 | 100 |
| train_FD002.txt | 53759 | 260 |
| train_FD003.txt | 24720 | 100 |
| train_FD004.txt | 61249 | 249 |
| test_FD001.txt | 13096 | 100 |
| test_FD002.txt | 33991 | 259 |
| test_FD003.txt | 16596 | 100 |
| test_FD004.txt | 41214 | 248 |
| RUL_FD001.txt | 100 | 100 |
| RUL_FD002.txt | 259 | 259 |
| RUL_FD003.txt | 100 | 100 |
| RUL_FD004.txt | 248 | 248 |

## What is not in the NASA files

Calendar dates, flight hours, repair duration, customers, subscriptions, and
revenue are not in C-MAPSS. Those fields are produced by PlantPulse and marked
`is_synthetic` or described as modeled. See `docs/decisions.md`.
