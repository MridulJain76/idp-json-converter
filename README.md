# 📄 IDP JSON to Excel Converter

A production-ready Streamlit web application for converting nested IDP (Intelligent Document Processing) JSON output into structured, formatted Excel files.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Streamlit](https://img.shields.io/badge/streamlit-1.31.0+-red.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## ✨ Features

### 🔧 Robust JSON Parsing
- **Multi-step fallback parsing** - Handles invalid/non-strict JSON automatically
- Single quotes → Double quotes conversion
- Python-style `True`/`False`/`None` → JSON format
- Trailing commas removal
- Mixed JSON + text content extraction
- 5-step parsing strategy ensures maximum compatibility

### 📊 Smart Data Extraction
- Automatic navigation to `payload.intents[0].data`
- Structured grouping (General Information, Primary Beneficiaries, Contingent Beneficiaries)
- Snake_case → Title Case conversion
- Handles nested arrays and objects
- Confidence score inheritance
- Includes empty values for complete data visibility

### 🎨 Interactive UI
- **Summary Metrics**: Total entities, groups, average confidence
- **Advanced Filtering**:
  - Filter by group
  - Confidence threshold slider
  - Hide empty values toggle
  - Real-time search
- **Color-coded Confidence Levels**:
  - 🔴 Red: < 0.7 (Low confidence)
  - 🟡 Yellow: 0.7-0.85 (Medium confidence)
  - 🟢 Green: > 0.85 (High confidence)
- Scrollable table with sticky headers
- Visible grid borders

### 💾 Export Options
- **Excel (.xlsx)** with full formatting:
  - Confidence-based cell colors
  - Borders and styling
  - Auto-adjusted column widths
  - Custom filename support
- **CSV** export for data portability

## 🚀 Quick Start

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/idp-json-converter.git
   cd idp-json-converter
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Usage

1. **Run the application:**
   ```bash
   streamlit run app.py
   ```

2. **Access the app:**
   - Open your browser to `http://localhost:8501`

3. **Process JSON:**
   - Paste raw JSON in the text area OR upload a .json file
   - Optionally enable "Remove low confidence fields (< 0.8)"
   - Click "Process JSON"
   - Apply filters as needed
   - Enter custom filename
   - Download as Excel or CSV

## 📁 Project Structure

```
idp-json-converter/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── PARSING_GUIDE.md               # Detailed parsing documentation
├── .gitignore                     # Git ignore rules
└── test_structured_grouping.json  # Sample test file
```

## 📋 Example Input

```json
{
  "payload": {
    "intents": [
      {
        "data": {
          "contract_or_policy_number": {
            "value": "CT60010541",
            "confidence": 0.95
          },
          "primary_beneficiaries": {
            "value": [
              {
                "first_name": {"value": "John", "confidence": 0.98},
                "last_name": {"value": "Doe", "confidence": 0.97}
              }
            ],
            "confidence": 0.75
          }
        }
      }
    ]
  }
}
```

## 📊 Example Output

| Group | Entity Name | Value | Confidence |
|-------|-------------|-------|------------|
| General Information | Contract Or Policy Number | CT60010541 | 0.95 |
| Primary Beneficiaries | First Name | John | 0.98 |
| Primary Beneficiaries | Last Name | Doe | 0.97 |

## 🔍 Robust JSON Parsing

The app handles various invalid JSON formats:

### Supported Formats
- ✅ Single quotes: `{'name': 'John'}`
- ✅ Python booleans: `True`, `False`, `None`
- ✅ Trailing commas: `{"name": "John",}`
- ✅ Mixed format: All issues combined
- ✅ JSON in text: Extracts JSON blocks automatically

### 5-Step Fallback Strategy
1. Standard JSON parsing
2. Auto-correction (fix quotes, commas, booleans)
3. Python `literal_eval`
4. Cleaned + `literal_eval`
5. Extract JSON block from mixed content

See [PARSING_GUIDE.md](PARSING_GUIDE.md) for detailed documentation.

## 🛠️ Technical Details

- **Framework**: Streamlit 1.31.0+
- **Data Processing**: Pandas 2.2.0+
- **Excel Export**: openpyxl 3.1.2+
- **Python**: 3.8+
- **Memory Efficient**: Uses BytesIO (no disk writes)
- **Performance**: Handles 5-10MB+ JSON files

## 📦 Requirements

```
streamlit==1.31.0
pandas==2.2.0
openpyxl==3.1.2
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 👤 Author

Your Name - [Your GitHub Profile](https://github.com/yourusername)

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Excel formatting with [openpyxl](https://openpyxl.readthedocs.io/)
- Data processing with [Pandas](https://pandas.pydata.org/)

## 📞 Support

For issues, questions, or suggestions, please [open an issue](https://github.com/yourusername/idp-json-converter/issues).

---

⭐ If you find this project useful, please consider giving it a star!
