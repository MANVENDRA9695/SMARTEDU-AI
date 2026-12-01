# SmartEdu-AI Explainable Analysis

## Current Implementation

The application uses a rule-based explainable analysis engine. This is intentional and avoids falsely claiming a trained ML model.

## Inputs

- Attendance percentage
- Academic assessment percentages
- Academic trend
- Total coding problems solved

## Thresholds

- Attendance warning: below 75 percent
- Academic strength: at least 75 percent
- Coding consistency: at least 50 problems across stored records
- Declining trend: three consecutive lower assessment percentages

## Output

- Strengths
- Improvement areas
- Personalized suggestions
- Overall transparent score

## Future ML Requirements

A genuine ML model requires a suitable labeled dataset, training and test split, preprocessing, cross-validation, metrics, model versioning, and documented limitations. No real student dataset is assumed in this project.
