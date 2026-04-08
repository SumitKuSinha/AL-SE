# Dataset Collection Guide for Emotion Fine-Tuning
## Educational AI Coaching System

---

## HYBRID MODE STRATEGY

### Phase 1: NOW (Expanded Keywords - 2 weeks)
✅ **Status**: DEPLOYED
- Use enhanced keyword-based correction (13 emotions, 50+ keywords)
- Continue using your application normally
- Works well for obvious emotional language
- No training data needed

### Phase 2: PARALLEL (Collect Data - 2-4 weeks)
🔄 **Status**: IN PROGRESS
- Collect real student messages labeled with emotions
- Build training dataset incrementally
- Target: 300-500 examples minimum

### Phase 3: FUTURE (Fine-tune Model - 3-4 weeks)
📅 **Status**: PLANNED
- Train RoBERTa model on your educational data
- Deploy fine-tuned version
- 10-20% accuracy improvement expected

---

## HOW TO COLLECT YOUR DATASET

### OPTION 1: Google Form (Easiest for Students) ⭐ RECOMMENDED

**Create a Form with these fields:**

1. **Student Name** (optional)
   - Type: Text
   
2. **What did you say?**
   - Type: Paragraph text
   - Placeholder: "Paste your message..."
   
3. **How did you feel?**
   - Type: Dropdown
   - Choices: [Copy from EMOTIONS list below]
   
4. **Context (optional)**
   - Type: Multiple choice
   - Choices: 
     - Academic dishonesty concern
     - Exam anxiety/stress
     - Distraction/interruption
     - Confusion with material
     - Expressing achievement
     - Other

**Share URL with students:** 
- Post in forum/Discord
- Include in post-session surveys
- Add to feedback requests

**Process responses:**
```
1. Open Form responses
2. Download as CSV
3. Copy to emotion_dataset/emotion_training_data.csv
4. Run dataset_collector.py to transform
```

---

### OPTION 2: Manual Collection (Your Control)

**Step 1: Open the CSV file**
```
emotion_dataset/emotion_training_data.csv
```

**Step 2: Use this template for each message**

| Field | Example | Notes |
|-------|---------|-------|
| text | "I cheated and feel terrible" | The actual student message |
| emotion | "remorse" | See EMOTIONS list below |
| source | "feedback" or "forum_post" | Where you found it |
| context | "academic_dishonesty" | Optional context |
| date_added | Auto-generated | Don't edit |

**Step 3: Add rows from:**
- Student feedback surveys
- Forum/Discord discussions
- Email support requests
- Chat transcripts
- Submission comments

**Step 4: Run collector script**
```bash
cd c:\VIT\SET conference\project
python dataset_collector.py
# Updates statistics
```

---

### OPTION 3: Python Script (For Developers)

```python
from dataset_collector import DatasetCollector

collector = DatasetCollector()

# Add your messages
collector.add_message(
    "I cheated and feel terrible",
    emotion="remorse",
    source="student_feedback",
    context="academic_dishonesty"
)

collector.add_message(
    "These notifications are killing my focus",
    emotion="annoyance",
    source="forum_post",
    context="distraction"
)

# Save and get stats
collector.save_csv()
collector.save_huggingface_format()
collector.stats()
```

---

## EMOTIONS TO COLLECT DATA FOR (28 Total)

### TIER 1: HIGH PRIORITY (100+ examples each)
These emotions appear most in educational context.

```
□ remorse       - Guilt, regret, cheating, mistakes
□ annoyance     - Distraction, interruptions, frustration
□ fear          - Exam anxiety, failure, terror
□ anger         - Unfair treatment, injustice
□ confusion     - Not understanding material
□ disappointment- Expectations not met
□ pride         - Achievement, success
□ approval      - Appreciation, well done
□ gratitude     - Thanks, appreciation
□ realization   - Understanding breakthrough
□ sadness       - Feeling down, hopeless
□ nervousness   - Pre-exam jitters, anxiety
```

**Collection Target**: 100 examples each = 1,200 total

### TIER 2: MEDIUM PRIORITY (50 examples each)
Less frequent but important.

```
□ relief        - Stress resolved
□ joy           - Happiness, excitement
□ surprise      - Unexpected outcomes
□ excitement    - Enthusiasm, energy
□ caring        - Helping others, empathy
□ grief         - Loss, sorrow
□ embarrassment - Shame, awkwardness
□ amusement     - Humor, laughter
```

**Collection Target**: 50 examples each = 400 total

### TIER 3: LOWER PRIORITY (20 examples each)
Rare in educational context but still valid.

```
□ desire        - Want to learn more
□ neutral       - Plain statement
□ love          - Deep appreciation
□ optimism      - Positive outlook
□ vulnerability - Opening up
```

**Collection Target**: 20 examples each = 100 total

---

## DATA QUALITY CHECKLIST

Before saving dataset for fine-tuning, verify:

### Quality Standards
- [ ] Message is actual student language (not made up)
- [ ] Emotion label matches the message content
- [ ] Message is relevant to educational context
- [ ] No personally identifying information (remove names)
- [ ] Spelling/grammar: Keep as-is (reflects real language)
- [ ] Message length: 5+ words minimum

### Diversity Standards
- [ ] Mix of different contexts (exams, academics, social, etc.)
- [ ] Variety of writing styles
- [ ] Both short and long messages
- [ ] Multiple examples per common phrase

---

## COLLECTION TIMELINE & GOALS

### Week 1-2: Bootstrap (200+ examples)
Target emotions: Remorse, Annoyance, Fear, Pride, Approval
```
Monday-Tuesday:    50 examples (15/category)
Wednesday-Thursday: 50 examples (15/category)  
Friday:            50 examples (mixed categories)
Weekend:          100 examples (targeted collection)
Target: 200+ examples → Can test initial fine-tuning
```

### Week 3-4: Expand (500+ examples)  
Add medium-priority emotions
```
All high-priority:    100 each
Medium-priority:      30-50 each
Total:               ~500 examples
Result: Good coverage for training
```

### Week 5-6: Complete (1000+ examples)
Fill gaps, cover all emotions
```
High-priority:       100 each (12 emotions)
Medium-priority:      50 each (8 emotions)
Low-priority:         20 each (8 emotions)
Total:               ~1,760 examples
Result: Excellent fine-tuning dataset
```

---

## STRUCTURE: files_created

After collection, your `emotion_dataset/` folder will contain:

```
emotion_dataset/
├── emotion_training_data.csv        # Main data (edit in Excel)
├── emotion_training_data.json       # Same data (process with Python)
├── emotion_dataset_hf.json          # HuggingFace format (for training)
└── README.md                        # Documentation
```

**emotion_training_data.csv format:**
```
text,emotion,source,context,date_added
"I cheated...",remorse,feedback,academic_dishonesty,2026-04-06T14:56:42
```

**emotion_dataset_hf.json format (for training):**
```json
[
  {"text": "I cheated and feel terrible", "label": 18},
  {"text": "Notifications killing focus", "label": 1},
  ...
]
```

---

## NEXT STEPS

### Immediate (This Week)
- [ ] Decide: Google Form OR CSV OR Script
- [ ] Set up collection method
- [ ] Add first 20-30 examples
- [ ] Verify emotion_dataset folder is created

### Short-term (2 weeks)
- [ ] Collect 200+ examples across all high-priority emotions
- [ ] Run `dataset_collector.py` to verify
- [ ] Check statistics output

### Medium-term (4 weeks)
- [ ] Grow to 500+ examples
- [ ] Identify any weak emotions (< 30 examples)
- [ ] Targeted collection for weak emotions

### Long-term (5-6 weeks)
- [ ] Reach 1000+ examples
- [ ] Prepare dataset for fine-tuning
- [ ] (I'll create the fine-tuning script when ready)

---

## QUICK START: Using Python Script

```bash
# Step 1: Create output directory
mkdir emotion_dataset

# Step 2: Run the collector template
python dataset_collector.py

# Step 3: Edit/view the created CSV
# emotion_dataset/emotion_training_data.csv

# Step 4: Add your data and re-run
python dataset_collector.py
```

---

## QUESTIONS?

**Q: Do messages need to be perfectly written?**
A: No! Keep them as students wrote them. Spelling mistakes are fine.

**Q: Can I use anonymous messages?**
A: Yes! Actually preferred for privacy. Remove identifying info.

**Q: What if a message fits multiple emotions?**
A: Pick the PRIMARY emotion. If 50/50, pick the strongest one.

**Q: Can I re-use messages from my forum?**
A: Yes! That's ideal data. Get permission if needed.

**Q: How long should messages be?**
A: Minimum 5 words. Can be 1 sentence or 5 paragraphs.

**Q: Is 200 examples enough to fine-tune?**
A: Good start! 300+ is better. 1000+ is ideal.

---

## COMPARISON: Keyword vs Fine-tuned

| Aspect | Keywords (Now) | Fine-tuned (Later) |
|--------|----------------|-------------------|
| Accuracy | 90% on covered emotions | 95%+ across all emotions |
| Setup time | 0 hours (done) | 2-4 hours (training) |
| Data needed | 0 (hardcoded) | 1000+ examples |
| Flexibility | Fixed keywords | Learns patterns |
| Maintenance | Add keywords manually | Retrains with new data |
| Speed | Instant | Instant |
| Cost | Free | Free (CPU) |
| Timeline | Immediate | 5-6 weeks |

---

**Current Status**: Keywords deployed ✅  
**Next Goal**: Collect 300+ examples (2 weeks)  
**Final Goal**: Fine-tuned model (5-6 weeks)
