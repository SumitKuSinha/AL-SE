# EXAMPLE DATA SAMPLES
## Real Student Messages with Proper Emotion Labels

Below are realistic examples of student messages you should collect and label.

---

## CATEGORY 1: ACADEMIC DISHONESTY (Remorse)

```csv
text,emotion
"I cheated on that quiz and I feel terrible about it.",remorse
"I copied the homework solution online and I regret it.",remorse
"I shouldn't have looked at another student's answer. I feel ashamed.",remorse
"I plagiarized that essay and now I feel wrong about it.",remorse
"I used an AI tool to write my homework and I feel terrible.",remorse
"I made a terrible mistake by cheating. I'm deeply sorry.",remorse
```

---

## CATEGORY 2: DISTRACTION/INTERRUPTION (Annoyance)

```csv
text,emotion
"Everyone keeps texting me while I'm trying to focus.",annoyance
"The notifications are killing my concentration.",annoyance
"I hate when people keep interrupting me during studying.",annoyance
"Friends texting me is so annoying when I'm working.",annoyance
"The constant notifications are bothering me.",annoyance
"These distractions are really annoying me right now.",annoyance
```

---

## CATEGORY 3: EXAM ANXIETY (Fear)

```csv
text,emotion
"I'm terrified I'll fail this exam. My heart is racing.",fear
"I'm so scared I won't understand the exam questions.",fear
"The upcoming test is making me panic.",fear
"I'm worried I won't pass. I can't do this.",fear
"I'm afraid this material is too hard for me.",fear
"Just thinking about the exam is making me anxious and nervous.",fear
```

---

## CATEGORY 4: UNFAIR TREATMENT (Anger)

```csv
text,emotion
"This grading is totally unfair! I'm so angry.",anger
"That's unjust how they marked my paper. I hate it.",anger
"I'm furious about how I was treated in class.",anger
"This is discriminating against me and I'm mad about it.",anger
"The favoritism in grading is infuriating.",anger
"I rage against the unfair expectations put on us.",anger
```

---

## CATEGORY 5: NOT UNDERSTANDING (Confusion)

```csv
text,emotion
"This explanation makes absolutely no sense to me.",confusion
"I'm confused about how to solve this problem.",confusion
"I don't understand the concept at all.",confusion
"What? I'm lost. Can you explain it again?",confusion
"This material is so unclear. I'm bewildered.",confusion
"I huh? I don't get how this works.",confusion
```

---

## CATEGORY 6: WRONG EXPECTATIONS (Disappointment)

```csv
text,emotion
"I expected better feedback on my work.",disappointment
"That explanation let me down. I thought it would be clearer.",disappointment
"The result is worse than I hoped for.",disappointment
"I'm disappointed in how this turned out.",disappointment
"That didn't work as well as I thought it would.",disappointment
"I was hoping for better results but fell short.",disappointment
```

---

## CATEGORY 7: SUCCESS/ACHIEVEMENT (Pride)

```csv
text,emotion
"I finally understood this concept! I'm so proud of myself!",pride
"I aced that exam! I feel accomplished.",pride
"I nailed the presentation! I'm proud.",pride
"I finally made it through this difficult topic.",pride
"I mastered this challenging concept!",pride
"My hard work paid off and I'm proud.",pride
```

---

## CATEGORY 8: APPRECIATION (Approval)

```csv
text,emotion
"Great explanation! That really helped me understand.",approval
"Excellent teaching approach. I love how you explained it.",approval
"Perfect! That made everything clear.",approval
"Brilliant example! I'm impressed.",approval
"Awesome job on that lesson. Well done!",approval
"Amazing feedback! This is fantastic.",approval
```

---

## CATEGORY 9: THANKFULNESS (Gratitude)

```csv
text,emotion
"Thank you so much for helping me understand this.",gratitude
"I really appreciate you taking the time to explain.",gratitude
"I'm so grateful for your guidance.",gratitude
"Thank you! You helped me so much.",gratitude
"I'm indebted to you for the support.",gratitude
"I feel blessed to have such helpful teachers.",gratitude
```

---

## CATEGORY 10: BREAKTHROUGH (Realization)

```csv
text,emotion
"Oh I finally see how this works!",realization
"Aha! Now I understand the concept!",realization
"Wait... oh now I get it!",realization
"It suddenly clicked for me!",realization
"I finally understand how to do this!",realization
"That example helped it all dawn on me.",realization
```

---

## CATEGORY 11: FEELING DOWN (Sadness)

```csv
text,emotion
"I'm so sad about my test results.",sadness
"I feel depressed about not understanding anything.",sadness
"Everything feels hopeless right now.",sadness
"I'm down and feel like giving up.",sadness
"This is making me really unhappy.",sadness
"I feel miserable about my performance.",sadness
```

---

## CATEGORY 12: NERVOUSNESS

```csv
text,emotion
"I'm so nervous about presenting tomorrow.",nervousness
"My heart is racing. I'm jittery and anxious.",nervousness
"I'm uncomfortable with public speaking.",nervousness
"I'm tense and can't focus because of the exam.",nervousness
"Butterflies in my stomach. I'm really fidgety.",nervousness
"I'm trembling - I'm so nervous about this.",nervousness
```

---

## CATEGORY 13: EXCITEMENT/JOY (Bonus)

```csv
text,emotion
"I'm so excited to learn about this new topic!",joy
"This class makes me happy! I love it!",joy
"I'm thrilled about the project we're starting!",joy
"This is amazing! I'm having so much fun learning!",joy
"I'm delighted with how well I'm doing!",joy
```

---

## HOW TO USE THESE SAMPLES

### Option A: Copy into Your CSV
1. Open `emotion_dataset/emotion_training_data.csv`
2. Copy rows from above into the spreadsheet
3. Keep the header row
4. Save as CSV

### Option B: Use as Reference
- When collecting from students, refer to these for similar messages
- They show typical emotional language patterns
- Use them to verify correct emotion labels

---

## TIPS FOR COLLECTING SIMILAR DATA

### For REMORSE: Listen for...
- Words: cheat, guilty, terrible, regret, mistake, ashamed, wrong
- Situations: Academic dishonesty, plagiarism, unfair advantage

### For ANNOYANCE: Listen for...
- Words: annoying, annoyed, killing, distracting, interrupting, pest
- Situations: Distraction, notifications, interruptions, bothering

### For FEAR: Listen for...
- Words: terrified, scared, panic, worried, anxious, afraid
- Situations: Exam anxiety, failure worry, difficulty concerns

### For ANGER: Listen for...
- Words: angry, mad, furious, hate, unfair, unjust, rage
- Situations: Unfair treatment, injustice, discrimination

### For CONFUSION: Listen for...
- Words: confused, don't understand, no sense, lost, unclear, huh
- Situations: Material not understood, unclear explanations

### For DISAPPOINTMENT: Listen for...
- Words: disappointed, let down, expected better, fell short
- Situations: Unmet expectations, worse than hoped

### For SADNESS: Listen for...
- Words: sad, depressed, down, unhappy, hopeless, miserable
- Situations: Low scores, failure, lack of progress

### For APPROVAL: Listen for...
- Words: great, excellent, amazing, perfect, love, impressive
- Situations: Positive feedback, satisfaction, appreciation

### For GRATITUDE: Listen for...
- Words: thank, appreciate, grateful, helpful, blessed
- Situations: Receiving help, good support, appreciation

### For PRIDE: Listen for...
- Words: proud, achieved, accomplished, nailed, mastered, success
- Situations: Good grades, breakthrough, overcoming challenge

### For REALIZATION: Listen for...
- Words: realize, understand, aha, click, oh I get, finally see
- Situations: Moment of understanding, breakthrough, clarity

### For NERVOUSNESS: Listen for...
- Words: nervous, jittery, anxious, tense, uneasy, butterflies
- Situations: Before presentations, exams, or big moments

---

## RANDOM MIXED EXAMPLES (Testing)

```csv
text,emotion
"I'm so anxious about my presentation tomorrow morning.",nervousness
"That was unfair and I'm really angry about it.",anger
"I finally figured out how quadratic equations work!",realization
"I'm sorry I copied that. I feel terrible.",remorse
"Thank you for explaining this so clearly!",gratitude
"I'm excited to start learning about biology.",joy
"Nothing makes sense. I'm completely lost.",confusion
"All these text notifications are driving me crazy.",annoyance
"I'm devastated about my test result.",sadness
"I achieved my goal and feel amazing!",pride
"The teacher really helped me understand this.",approval
"I'm terrified I'll fail the final exam.",fear
"You really disappointed me with that feedback.",disappointment
"I'm so grateful for all your help.",gratitude
```

---

## CHECKLIST: Before Adding Data to Dataset

For each message, verify:

- [ ] **Authentic**: Is this real student language or made up?
- [ ] **Educational context**: Does it relate to school/learning?
- [ ] **Minimum length**: Is it at least 5 words?
- [ ] **Privacy**: No names or identifying information?
- [ ] **Emotion match**: Does the label match the message?
- [ ] **Clear emotion**: Is the primary emotion obvious?

---

## COLLECTION WORKFLOW

### Daily (10 minutes)
```
1. Review student interactions (forum, chat, feedback)
2. Copy messages that show emotional language
3. Pick the PRIMARY emotion from 28 emotions list
4. Add row to emotion_dataset/emotion_training_data.csv
5. Save
```

### Weekly (15 minutes)
```
1. Run: python dataset_collector.py
2. Check statistics output
3. Note which emotions are weak (< 20 examples)
4. Target weak emotions in next week's collection
```

### Monthly
```
1. Review all collected data
2. Check for duplicates or errors
3. Plan for fine-tuning
```

---

**Remember**: Quantity is good, but QUALITY is better.
One perfectly labeled message is worth more than three poorly labeled ones.

Good luck with your data collection! 🎯
