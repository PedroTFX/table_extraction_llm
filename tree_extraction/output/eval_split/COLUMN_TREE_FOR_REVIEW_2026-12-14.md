# The column decision tree, for review (2026-12-14)

This is the tree exactly as it ran in the end-to-end runs of 2026-12-11: the frozen column tree (`tree_extraction/src/v24/column_tree.py`, commit 8007174e) plus the `property_check` node those runs add after `kind = organism_property`. Section 5 shows the change now under test (the place split). The texts below are rendered from the code (`column_tree.render()`), not retyped.

## 1. What the tree does, and with which model

- One table at a time. For each column, the tree asks a chain of **single-choice questions** until it reaches a leaf, which is a template field (Darwin Core style) or `none` (not written).
- The decision model is **nimble 9B** (local, one GPU, through Ollama's structured `/v1/systemone` endpoint, context about 8k tokens). Each answer returns a **probability for every option**. The pipeline keeps the greedy path; the probabilities are stored with each step (`kind:record_context(0.94) > record_context:place(1.00) > ...`).
- Questions at the same node for several columns of one table go in **one request**: they share the table description, and each has its own instructions and options.
- **Constraints any redesign must keep:** it must run on a local PC with one GPU, one request at a time; examples in prompts are made up and generic (any organism group, not taken from the papers); no paper-specific rules; the model decides, and code only measures geometry, picks the questions and applies the answers.

## 2. What a column's field means downstream (read this before judging the leaves)

A field is assigned to a **column**, and the assembly turns it into rows. So these leaves are not about a single cell:

| Column field | What the assembly does with it |
|---|---|
| `verbatimIdentification` | The column names each row's organism (or a higher group, or the name's author). |
| `measurementType` | **A trait column.** In a wide table: the header is the trait name, and each cell is the row organism's value for it. One output row per organism × trait column. In a long table (`cells_name_property`): the cells are trait names. |
| `measurementValue` | Only in long tables: the cells are values of a trait named in **another** column of the same row (with `measurementStatistic` taken from the header if it names one). |
| `sex`, `lifeStage`, `caste`, `verbatimLocality`, `verbatimCoordinates`, `verbatimEventDate`, `measurementMethod`, `samplingProtocol`, `sampleTreatment` | Row fields: copied onto every output row made from that table row. |
| `measurementStatistic`, `measurementUnit`, `sampleSizeValue` | Qualify the trait values in the same row. |
| `measurementRemarks`, `associatedReferences`, `externalLink`, `associatedOccurrences` | Copied as is. |
| `none` | Not written. |

So `associated_organism → measurementType` means: the header ("Host plant") becomes the trait name and the cells (the host names) become its values. `property_spread → measurementType` means: a trait column whose header also names a statistic ("Frond length SD"); the statistic is applied later.

How values are decoded (codes, yes/no, units, legends) is **not** decided in this tree. Separate stages run after tagging and never change a column's field. Section 6 lists them.

## 3. How a question is put to the model

Every question for a table is sent with this **table description** (shrunk in two steps, 300/120/0 characters of paper start and 4/3/2 rows, when the prompt would not fit):

```
A table from a scientific paper is being mapped, column by column, to a template that records organisms and their
characteristics (traits).

Paper start: <first 300 characters of the paper>

Headers: <header 1> | <header 2> | ... (up to 40 listed)

First rows (8 of <n> columns):
<4 rows, cells clipped to 22 characters>

<lines found outside the header: caption, section lines>
What each row holds (decided earlier): <the description of the table_kind answer>
The column naming each row's organism (decided earlier): '<header>'.      (or: "No column names each row's organism ...")
```

Then the question itself, built from the node:

```
instructions: Column '<header>' (values: <up to 6 distinct cells>). Cell facts (measured): 100% of cells are numbers
              once units are set aside. Header facts (measured): the header ends with a statistic (mean ± SD).
              What do its cells record?
options:      {<option name>: <option description>, ...}
```

**Measured in code, not by the model** (`{facts}` in the question texts below):
- the share of cells that are numbers once citations, footnote marks, `(n = x)`, `±` spreads, bracketed spreads, ranges, units, trailing letters and `< >` signs are peeled off;
- the share that look like two-word Latin names, or single capitalised words, and how many end in a rank ending (`-idae` family, `-inae`, `-ini`, `-oidea`, `-aceae`);
- the share that look like "Name, year";
- whether the header ends with a statistic (mean ± SD, median, SD, range, ...).

**Shortcuts in code:**
- A column whose cells are at least 80% numbers once peeled skips `cell_shape` and starts at `kind`.
- `organism_column` offers only the columns whose cells look like Latin names (at least 30% binomials, or at least 50% single Latin words). With no such column, the answer is `none` without a question.
- When the chosen organism column holds full binomials, `organism_name` drops the `row_organism` option for the other columns.
- Tables with more than 40 columns: 40 are asked, with the organism candidates always kept.
- The `organism_property` node is asked only when `table_kind` is `long_format`; in any other table, `organism_property` leads straight to `measurementType`.

## 4. The tree as it ran (2026-12-11)

```
TABLE LEVEL  (asked once per table, together; the answers become context lines for every column question)
  table_kind: What does each row of this table hold?
    - organism_traits: One organism per row: a species or another taxon (a genus, a morphospecies). The other columns either name groups the organism belongs to (its family, its order) or give its characteristics (its measurements, its categories, what it does or where it lives).
    - specimens: One individual per row: a single collected, observed or measured individual, with the values recorded on it. Several rows can belong to the same species.
    - long_format: One characteristic per row (a long layout): one column names the characteristic (its cells read, for example, 'frond length', 'leaf width') and other columns give its value; the organism repeats over several rows, or is named in the caption or the header.
    - counts: Counts per row: how many individuals of an organism were found at a site, in a sample, on a date or under a treatment (abundance, occurrence, presence at sites).
    - statistics: A result of an analysis per row: the output of a statistical test or model (estimates, test statistics, p-values, correlations, information criteria), not values describing organisms.
    - other: Anything else: descriptions of sites or environments, definitions of codes or abbreviations, methods, or lists of names without values.
  organism_column: Which column names the organism that each row is about, the organism the table's other columns describe? It is the column whose cells are the scientific names of those organisms: species names, or genus names when the organisms are identified only to genus ('Velora brevis', 'Velora sp. 2'). A column of their families or orders does not qualify, nor a column naming another organism they use, such as a host, a prey or a food plant.
    - <one option per candidate column, described by its first values and its measured cell facts>
    - none: No column names it: the whole table is about one organism named in the caption or the text, or its rows are not organisms (sites, samples, results).

COLUMN LEVEL
  (code) cells >= 80% numbers once peeled -> start at [kind]; otherwise start at [cell_shape].
  [cell_shape] Column '{h}' (values: {values}).{facts} What do the cells look like?
    - latin_binomials: Scientific names of two words: a genus followed by a species epithet or by a placeholder for an unnamed species ('Velora brevis', 'Velora sp.', 'Tamnidae sp. 3').
      [organism_name] Column '{h}' (values: {values}).{facts} It names organisms. Which ones?
        - row_organism -> verbatimIdentification: The organism the row is about, the one the other columns describe: its full scientific name, or one part of that name when it is split over columns (the genus in one column, the species epithet in another).
        - higher_rank -> verbatimIdentification: A group that the row's own organism belongs to, at any rank above the genus (including a tribe, a subfamily, a family, a suborder, an order or a class). The organism of every row belongs to the group named in that row's cell, and several rows can share one group.
        - associated_organism -> measurementType: A DIFFERENT organism, neither the row's organism nor a group it belongs to: one that the row's organism lives on or in, feeds on, carries, is eaten or parasitised by, or depends on (a host, a prey, a food plant, a partner). The cell may give that other organism's own family; it is still a different organism.
        - taxon_code -> none: A short code standing for the row's organism instead of its name (for example 'Vel.bre' for Velora brevis).
        - name_author -> verbatimIdentification: The author and year of the organism's name ('Halvorsen, 1931'), not a name of an organism.
        - not_a_name: Not names of organisms after all: the cells hold something else, such as a characteristic, a category, a place, a code, or a mark indicating presence or absence (e.g. X, + or ✓).
          [kind] Column '{h}' (values: {values}).{facts} What do its cells record?
            - organism_property: A characteristic of the organism itself: what it is like, what it does, or where and when it lives. Measurements of its body or parts, its diet, behaviour, social life or reproduction, its number of generations a year, its season of activity, the stage in which it passes an unfavourable season, the habitats where it lives, breeds or shelters, the hosts or foods it uses, the geographic or altitudinal range it is known from. As numbers, categories, yes / no or codes. Still a characteristic when the cells are stages, sexes, months or places, if the header names something about the organism ('Dormant stage' = seed, 'Breeding months' = Mar-Jun). Not a characteristic: whether, or how often, the organism was found at the study's own sites, plots, dates or samples (that is about the sampling), and its classification (family, order), which is a name.
              [property_check] Column '{h}' (values: {values}).{facts} Is it about the organism itself, or about the study's sampling or analysis?
                - organism: A characteristic of the organism, colony or species itself: what it is like, how it functions or behaves, its ecological relationships or its life history, as measured in the study or reported in the literature. It includes numbers that belong to the organism (also counts, when they hold for the individual, colony or species wherever it lives), measures of how strongly the species is tied to a kind of habitat, food or condition, and summaries (mean, range, spread) of such characteristics. A value measured on one sampled individual still belongs to that individual. It must describe the organism, not the site, plot, trap, date or sample where it was found.
                  [organism_property] Column '{h}' (values: {values}) records a characteristic of the organism. What does its HEADER say?
                    (asked only when table_kind is long_format; otherwise -> measurementType)
                    - header_names_property -> measurementType: The header is the NAME of one characteristic ('Frond length (cm)', 'Nest material', 'Broods per year') and the cells are its values.
                    - cells_name_property -> measurementType: The header is a general word ('Trait', 'Variable', 'Character') and the cells are the NAMES of characteristics, changing from row to row ('frond length', 'nest material').
                    - cells_are_values -> measurementValue + measurementStatistic from the header: The header is general or only a statistic ('Value', 'Measurement', 'Mean ± SD', 'Median') and the cells are values of a characteristic named in ANOTHER column of the row.
                - found_in_sampling -> none: How many organisms the study found, or whether it found them, at one of the study's own sites, plots, traps or dates. The value describes the result of sampling at that place or time, not a characteristic of the organism itself. It includes counts, percentages, relative abundance and frequency of capture.
                - record_or_sampling_detail: Information about the record or how it was collected: where, when, how or by whom the organism was sampled, or details identifying the sampled individual or record. It includes site, plot or sample identifiers, the habitat sampled, dates, traps, collection methods, collectors, observers, and the sex or role of the sampled individual when these describe the record rather than a characteristic being studied.
                  [record_context] Column '{h}' (values: {values}) describes the records or the sampling. What exactly?
                    - sex -> sex: The sex of the individuals recorded: male, female, both, or hermaphrodite. Not a ratio of the sexes.
                    - life_stage -> lifeStage: The developmental stage of the individuals recorded (for example egg, larva, adult, seedling). Not the stage in which the organism passes an unfavourable season, which is a characteristic of the organism.
                    - caste -> caste: The social role of the individuals recorded, in a species living in colonies with divided roles (for example a reproductive female, a worker, a soldier).
                    - sampling_place -> verbatimLocality: Where the sampling happened, as a place: a country, a region, a named site, a plot or site code, or the habitat sampled.
                    - coordinates -> verbatimCoordinates: Where the sampling happened, as coordinates: latitude and longitude, in degrees or decimals.
                    - sampling_time -> verbatimEventDate: When the sampling happened: a date, month, year, season or date range.
                    - measurement_method -> measurementMethod: How the VALUE was measured: the method, instrument or formula (for example 'dial gauge', 'water displacement').
                    - sampling_protocol -> samplingProtocol: How the individuals were COLLECTED or observed: the trap, net, transect or survey protocol (for example 'mist net', 'quadrat survey').
                    - treatment -> sampleTreatment: What was done to the individuals BEFORE they were measured or stored: preserved, dried, frozen, fixed.
                    - site_conditions -> none: Conditions of the sampling site, not of the organism: temperature, rainfall, vegetation, land use, distance.
                - analysis_result -> none: A value produced by analysing the study's data, rather than a characteristic of the organism or the result of sampling. It describes what an analysis calculated or found, such as a position or score on an analysis axis, a contribution or loading, a model term, coefficient or test result, or a genetic analysis measure.
                - code_or_reference: An identifier or note that points to something or provides information about a record, rather than describing a characteristic of the organism, a sampling result or an analysis result. It includes codes or abbreviations identifying an organism, specimen, colony or lineage, record or row numbers, publication references, and remarks. A code that represents a biological category or characteristic is not an identifier.
                  [other] Column '{h}' (values: {values}). Which of these is it?
                    - remarks -> measurementRemarks: Notes or remarks about a record or a measurement ('damaged', 'estimated').
                    - references -> associatedReferences: References to other publications ('Halvorsen et al. 1997', a DOI).
                    - links -> externalLink: Web links (URLs) to external resources.
                    - record_ids -> associatedOccurrences: Identifiers of other records of the same individuals: museum, herbarium or database numbers.
                    - taxon_code -> none: A short code standing for the row's organism instead of its name (for example 'Vel.bre').
                    - bookkeeping -> none: Row numbers, glossary terms or their definitions, or anything else.
            - record_context: About the recorded individuals or the sampling, not about the organism's biology: the sex, life stage or social role of the individuals measured; the place, coordinates or date of sampling; the conditions at the site; how the individuals were collected, treated or measured.
              [record_context] (see above)
            - counts_or_statistics: About the numbers rather than the organism: how many individuals were found, or whether they were found at all, at each of the study's sites, plots, dates or samples (abundance, presence, frequency, occurrences, totals per site), sample sizes, the unit of the values, a statistic of a characteristic named elsewhere (a header such as 'Mean ± SD', 'Median', 'Q1', 'CV'), or results of tests or models (estimates, test statistics, p-values, indices).
              [counts_or_statistics] Column '{h}' (values: {values}).{facts} It is about the numbers. Which?
                - abundance -> none: How many individuals were found per site, sample or date: abundance, number of individuals collected, totals, counts per site.
                - statistic_header -> measurementValue + measurementStatistic from the header: The HEADER names only a statistic, perhaps after a group ('Mean ± SD', 'Fledglings Mean ± SD', 'Median', 'Q1', 'CV'), and the cells are its values; the characteristic itself is named elsewhere (in another column, or in the caption).
                - statistic_name -> measurementStatistic: The cells are WORDS naming which statistic each row's value is ('mean', 'SD', 'SE').
                - property_spread -> measurementType: The header names a characteristic AND a statistic of it ('Frond length SD', 'Leaf width range'): the cells are values of that characteristic.
                - sample_size -> sampleSizeValue: The size of the sample behind a value: how many individuals, records or occurrences it rests on ('n', 'Occurrences'), or the length, area or time sampled.
                - unit -> measurementUnit: The unit the values are in: mm, g, %, days.
                - test_result -> none: Results of a statistical test or model: an estimate, a test statistic (t, F, chi-square), a p-value, AIC, R², a diversity or other index.
            - other: Notes or remarks, references to publications, links, record or specimen numbers, row numbers, glossary terms or their definitions, or anything else.
              [other] (see above)
    - single_latin_words: Single scientific names of one word, often capitalised or in capitals: a genus, or a group above it at any rank, such as a family, an order or a class ('Velora', 'Tamnidae', 'ORSIFORMES').
      [is_taxon] Column '{h}' (values: {values}).{facts} Do the cells contain scientific names rather than values of a characteristic of the organism? A name may identify the row's organism, a group it belongs to at any rank, or a different organism linked to it, such as a host or a prey. A taxonomic group stays a name even though belonging to it is also true of the organism.
        - yes: Names: each cell is a scientific name: the organism's genus, a group it belongs to at any rank above the genus (including a tribe, a family, a suborder, an order or a class; family names often end in -idae for animals or -aceae for plants), or another organism linked to it, such as a host or a prey.
          [organism_name] (see above)
        - no: A characteristic: the cells are values of something the organism is like, does or uses (a category, a state, a habit, a group defined by how it lives or feeds, a part of the body, a stage, yes / no), even when they are capitalised or look Latin.
          [kind] (see above)
    - author_year -> verbatimIdentification: The name of a person with a year: who described an organism's name, and when ('Halvorsen (1931)', 'Duprat, 1888').
    - everyday_words: Ordinary words or short phrases, in any case: categories, states, habitats, periods or yes / no ('EVERGREEN', 'fledgling', 'shaded slope', 'yes', 'Mar-Jun').
      [kind] (see above)
    - codes: Short codes, abbreviations or symbols whose meaning is given elsewhere ('Rk/Sd', 'Vel.bre', 'B', '+', 'Q4').
      [kind] (see above)
    - numbers_with_text: Numbers with something around them: a unit, a spread, a range or a reference in brackets ('12.4 cm', '3.1 ± 0.2', '4–7', '0.8 [12]').
      [kind] (see above)
```

Notes on the structure:
- Every non-name cell shape (`everyday_words`, `codes`, `numbers_with_text`, `is_taxon: no`, `not_a_name`) leads to the same `kind` question. The cell shape only decides whether the organism-name questions are asked; it never picks the field.
- `property_check` is a deliberate second look after `kind = organism_property` (evidence in section 7). In the frozen tree without it, `organism_property` leads straight to `measurementType` in non-long tables.
- `record_context` is reached in two ways: from `kind`, and from `property_check: record_or_sampling_detail`.

## 5. Under test now: the place split (2026-12-14)

GT convention, decided 2026-12-14: `verbatimLocality` is only a specific named place (a site, a town, a reserve, a plot code), never a general environment. A habitat, environment type or land use is a `measurementType`, both the species' habitat preference and the habitat where the specimens were found. Measured site conditions (temperature, rainfall) are not organism data and stay out. Checked against the GT: every habitat-like trait in the 80 tuning papers is a measurementType, and GT localities are named places only.

Change (in `record_context` only; nothing else edited):

```
[record_context]
  - place: Where the sampling happened, in words: a named place or a site or plot code, or the kind of habitat, vegetation or land use there.
    [place_kind] Column '{h}' (values: {values}) says where the sampling happened. Do its cells name the place, or say what kind of environment it was?
      - named_place -> verbatimLocality: A particular place that could be found on a map: a country, a region, a town, a reserve, a named site or locality, or a site or plot code ('Site 3', 'P12').
      - habitat_kind -> measurementType: A kind of habitat, environment, vegetation or land use that could occur in many places (for example grassland, orchard, wetland, pine woodland, city park).
  - site_conditions -> none: Measured conditions of the sampling site, not of the organism: temperature, rainfall, soil or water values, distance. Not the kind of habitat, vegetation or land use, which says where.
  (sex, life_stage, caste, coordinates, sampling_time, measurement_method, sampling_protocol, treatment unchanged)
```

Tag-stage result on the 80 tuning papers: 181 columns reach `place_kind` (116 named place, 65 kind of habitat). 71 columns in 30 papers change field because of the split. The targets flip as intended (a "Habitat type" column of old growth / logged forest / oil palm, and a "Habitat" column of forest / plantation, from verbatimLocality to measurementType). The split also pulls in columns that are not habitat categories, because `place_kind` has only two exits: "Proportion of grass-lands" (numbers), "NMDS axis 1 (range)", "income", "ID", "Method", and land-use or elevation columns in site-description tables. The end-to-end score of these 30 papers is being measured now.

## 6. Decisions made after the tags (other stages that can change a column's fate)

The tags are the first layer. Later stages, most of them also nimble questions, can drop, reroute or complete them:

- **v4** which column holds the organisms (organism tree)
- **v6** a table read long (names + values), wide, or not at all (structure tree)
- **v7** table kind again (traits / figure / model / sampling / other), and doubtful columns (kind tree)
- **v8** what each section label tells the rows below it (section tree)
- **v9** trait names from the paper's legends, column headers and long-table cells
- **v11** names still printed as codes; species-column duels
- **v12** a table without a header row continues the previous one of its width
- **v13** papers about one species: the paper's subject, its tables
- **v14** sex, caste, basisOfRecord, lifeStage from the template's lists (cells, section labels, captions, text)
- **v15** the statistic read again, with the sentences naming each trait
- **v16 / v17** duplicate records read once; underscores as spaces (code only)
- **v18** two-valued columns (0/1, obligate/not) written Yes/No, with which value means "has it"
- **v22** a table without an organism column inside one species' account takes that species
- **v23** the unit of each numeric trait column
- **v24 relevance** sampling tables asked again, tables of other organisms, columns that are no trait, species-level values written once
- **v24 rowlabel** row labels that complete a column's name or are statistics
- Decoding (separate from the tree): legend inventory, decoder and legend check turn codes into their printed meanings.

## 7. Evidence behind past decisions

- **Option-order bias.** In a six-way question, 16 of 28 answers changed when only the order of the options changed. An option such as "none" or "unsure" placed last pulls answers. Small models follow keywords in an option more than its negations: a sentence "A habitat in this category is the habitat where the study sampled" pulled real habitat traits into `found_in_sampling`.
- **Why `property_check` exists.** A hand review (2026-12-10) of 558 trait-tagged columns the GT does not use found nimble right on 260, wrong on 278 and arguable on 20. 220 of nimble's 232 wrongly trait-tagged GT-unused columns had passed `kind: organism_property`, after which a non-long table asked nothing more. With `property_check` (wording run 3): used columns 710 → 706, hand-reviewed right 260 → 340. It also broke some real 0/1-coded traits (some came back with the run 3 wording). It is not adopted into the frozen tree.
- **Noise.** Many answers sit at p 0.4–0.6, so a few columns flip from run to run (requests are batched on the GPU).
- **Size of the problem.** In the loss accounting (gemma reader, 80 tuning papers, mean per-paper F1 loss 0.338), column tags cost about 0.033 and later decision layers about 0.007. Larger blocks are source-vs-GT representation (0.087: category matrices the GT folds into one trait, fuzzy scores, composite values), decoding and value transformation (0.059), and prose / text-only values (0.048).
- **Frozen-tree baseline.** Revision 3 (2026-11-21) gets 96.7% of the GT-used columns right on the tuning papers.

## 8. What we would like the review to focus on

1. Wording that overlaps between options, or between nodes (for example `kind: record_context` vs `property_check: record_or_sampling_detail`; `site_conditions` vs `place`).
2. Nodes that would benefit from a third exit or a better split (for example `place_kind` for measured site values, as seen in section 5).
3. Whether the table-level answers (`table_kind`, `organism_column`) are used enough as context in the column questions. For example, could a site-description table stop habitat columns from becoming traits?
4. Any leaf whose field contradicts the GT conventions in sections 2 and 5.
5. Changes small enough to test one at a time against the tuning papers. A full redesign would have to be re-validated from scratch.
