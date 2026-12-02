---
name: classroom-context
description: Provides foundational classroom, school, schedule, and student demographic context for Franklin High School (room 105, Period 4 Geometry with high MLL population, Period 5 AP Statistics, Period 6 AP Computer Science). Use this skill whenever drafting or revising course reflections, lesson plans, unit plans, assessments, practicum logs, or coursework that requires classroom-specific context or student demographic details.
---

# Classroom Context & Teaching Profile: Franklin High School

This skill provides the factual classroom context, instructional environment, course breakdown, and student demographics for Zubair Ahmed's secondary teaching placement and coursework reflections.

---

## 1. School & Classroom Details

* **School:** Franklin High School
* **Room:** room 105
* **Teacher:** Zubair Ahmed
* **Role / Program:** Secondary Teacher Education Program (STEP) / Secondary Mathematics Teacher

---

## 2. Daily Schedule & Course Profiles

**Lesson format (all periods):** lessons fit 30 minutes (budget with `lesson-style`). No slides: the class works the same handout, with the teacher under the doc camera for short "Together" parts, then long student work time. Keep direct instruction short. Student copies print black and white, double-sided; keys may use red.

**Default deliverables** (built with `lesson-builder` from the unit folder `units/<course>/<unit-slug>/`, into `output/`):
* **Lesson** (`lessons/<id>.yaml`): student handout, lesson key, practice set, practice key, teacher guide, plus the unit's duplex student and key packets (PDF; DOCX packets need Word, which this Mac doesn't have).
* **Assessment** (`assessments/<stem>.yaml`, one YAML per form A, B, Retake): student copy, key, and teacher notes.

### Period 4: Geometry
* **Course:** High School Geometry
* **Demographics & Student Background:**
  * High proportion of Multilingual Learner (MLL) students.
  * Diverse linguistic backgrounds and varying levels of English language proficiency.
  * Wide range of prior formal schooling experiences and mathematics background.
* **Instructional Focus & Pedagogical Scaffolds (Synthesizing EDTEP 575):**
  * **Language Scaffolding & Disciplinary Literacy:** Explicit vocabulary routines, unpacking polysemous words (Roberts et al., 2022), word walls, tiered sentence frames (Rodriguez-Mojica, 2018), and graphic organizers (Frayer models, CER).
  * **Translanguaging & Meaning-First Approach:** Honoring home languages as an intellectual resource (García et al., 2017; Moschkovich, 2013). Prioritizing mathematical sense-making and rough-draft talk over initial grammatical perfection.
  * **Structured Reading Protocol (3-Reads):** The same word problem is read three times with no calculating (Read 1: "What is this problem about?" Read 2: "What are we trying to find out?" Read 3: "What information is important?"). This removes reading barriers without lowering cognitive demand. Full routine in `mll-literacy-scaffolding`.
  * **Multimodal Representations:** Heavy use of labeled and shaded visual diagrams (handouts print black and white), geometric manipulatives, interactive sketches (e.g., GeoGebra/Desmos), and physical models.
  * **Peer Discourse & Low-Stakes Talk:** Structured partner talk (Turn & Talk, Accountable Talk teacher moves), desk whiteboards for group collaboration, and collective problem-solving to lower affective filters.
  * **Asset-Based Mindset:** Honoring students' home languages, non-verbal geometric intuition, and collaborative cultural orientations (Hammond's collectivist framework) rather than viewing language learning as a deficit.
  * *Canonical Reading Reference*: See `mll-literacy-scaffolding` (`.agents/skills/mll-literacy-scaffolding/SKILL.md`). For assessment items, see `.agents/skills/lesson-write-step/references/item-rules.md`.

### Period 5: AP Statistics
* **Course:** Advanced Placement Statistics (College Board aligned)
* **Demographics & Student Background:**
  * Advanced elective course.
  * Students have largely self-selected into the course.
  * Students generally have stronger academic track records and higher academic confidence.
  * Low proportion of MLL students compared to Geometry.
* **Instructional Focus & Pedagogical Priorities:**
  * **Statistical Literacy & Communication:** Developing precise statistical writing and formal justifications (AP rubric standards: context, direction, units, hypotheses, conditions).
  * **Conceptual Depth:** Moving beyond rote formula application to genuine data interpretation, simulation, and inference logic (CED Big Ideas: VAR, UNC, DAT).
  * **Critical Thinking & Authentic Contexts:** Analyzing real-world datasets, experimental designs, and sampling bias. Addressing perfectionism or procedural dependency by fostering genuine inquiry and tolerance for ambiguity.

### Period 6: AP Computer Science
* **Course:** Advanced Placement Computer Science (AP CS A / AP CSP)
* **Demographics & Student Background:**
  * Advanced elective course.
  * Self-selected cohort with high academic motivation and interest in STEM/computing.
  * Lower proportion of MLL students.
* **Instructional Focus & Pedagogical Priorities:**
  * **Computational Thinking:** Algorithmic decomposition, abstraction, code tracing, and debugging persistence.
  * **Active Problem-Solving:** Live code demonstrations, pair programming, demystifying programming syntax, and hands-on laboratory exercises.
  * **Demystification & Access:** Actively breaking down intimidation barriers and impostor syndrome, reinforcing that computing genius belongs to everyone (Muhammad's *Unearthing Joy* framework).

---

## 3. Coursework & Reflection Applications

When drafting or refining assignments for teacher preparation courses (e.g., EDTEP 583 Math Methods, EDTEP 573 Assessment, EDTEP 564 Working in Schools, EDTEP 566 Creating Classrooms for All Students, EDTEP 593 Practicum/Field Experience):

1. **Classroom Grounding:** Always anchor examples, vignettes, and reflections in room 105 at Franklin High School.
2. **Pedagogical Juxtaposition:**
   * When discussing differentiation, compare the linguistic accessibility and visual support needed in **Period 4 Geometry** with the conceptual depth and formal academic argumentation demanded in **Period 5 AP Stats** and **Period 6 AP CS**.
   * Note how student self-selection impacts classroom culture: Period 4 represents a broad, mixed-readiness student body with significant language learning needs, while Periods 5 and 6 consist of self-selected students navigating high-stakes advanced coursework.
3. **Assessment Alignment (EDTEP 573 & 583):**
   * For Geometry, assessments must separate construct-relevant mathematical skills from linguistic load (using clear visuals, concise language, and scaffolding).
   * For AP Statistics, assessments must emphasize AP rubric criteria, contextual interpretation, and statistical reasoning.
4. **Culturally Responsive & Collectivist Framing (EDTEP 564 & 566):**
   * Reference collaborative structures (whiteboards, group tasks) that leverage collectivist strengths, especially for MLL learners in Period 4.
   * Frame student assets through Hammond (relational trust, processing through talk) and Muhammad (unearthing inherent genius and joy).

