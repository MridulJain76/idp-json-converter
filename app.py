"""
IDP JSON to Excel Converter
A production-ready Streamlit app for converting nested IDP JSON output to tabular format
"""

import streamlit as st
import pandas as pd
import json
import re
import ast
from io import BytesIO
from typing import Any, Dict, List, Tuple, Optional

# Page configuration
st.set_page_config(
    page_title="IDP JSON to Excel Converter",
    page_icon="📄",
    layout="wide"
)

def clean_json_string(json_str: str) -> str:
    """
    Clean messy JSON string by fixing common issues
    
    Args:
        json_str: Raw JSON string with potential issues
    
    Returns:
        Cleaned JSON string
    """
    # Remove BOM and extra whitespace
    json_str = json_str.strip().lstrip('\ufeff')
    
    # Replace Python boolean/null with JSON equivalents
    json_str = re.sub(r'\bTrue\b', 'true', json_str)
    json_str = re.sub(r'\bFalse\b', 'false', json_str)
    json_str = re.sub(r'\bNone\b', 'null', json_str)
    
    # Remove trailing commas before closing brackets/braces
    json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
    
    # Replace single quotes with double quotes (carefully)
    # Only replace single quotes that are likely string delimiters
    json_str = re.sub(r"(?<!\\)'([^']*?)(?<!\\)'", r'"\1"', json_str)
    
    return json_str

def attempt_literal_eval(json_str: str) -> Optional[Dict]:
    """
    Attempt to parse using ast.literal_eval for Python-style dictionaries
    
    Args:
        json_str: String to parse
    
    Returns:
        Parsed dictionary or None
    """
    try:
        result = ast.literal_eval(json_str)
        if isinstance(result, dict):
            return result
    except:
        pass
    return None

def extract_json_block(text: str) -> Optional[str]:
    """
    Extract largest JSON-like block from text using regex
    
    Args:
        text: Text containing JSON
    
    Returns:
        Extracted JSON string or None
    """
    # Try to find JSON object
    pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    matches = re.findall(pattern, text, re.DOTALL)
    
    if matches:
        # Return longest match
        return max(matches, key=len)
    
    return None

def parse_json_safely(json_text: str) -> Tuple[Optional[Dict], str, Optional[str]]:
    """
    Robustly parse JSON with multi-step fallback mechanism
    
    Args:
        json_text: Raw JSON text
    
    Returns:
        Tuple of (parsed_data, parsing_method, warning_message)
    """
    # Step 1: Try standard JSON parsing
    try:
        data = json.loads(json_text)
        return data, "Standard JSON", None
    except json.JSONDecodeError:
        pass
    
    # Step 2: Clean and retry
    try:
        cleaned = clean_json_string(json_text)
        data = json.loads(cleaned)
        return data, "Auto-corrected JSON", "⚠️ JSON was auto-corrected (fixed quotes, commas, booleans)"
    except json.JSONDecodeError:
        pass
    
    # Step 3: Try ast.literal_eval
    data = attempt_literal_eval(json_text)
    if data:
        return data, "Python literal_eval", "⚠️ Parsed as Python dictionary format"
    
    # Step 4: Try cleaned version with literal_eval
    cleaned = clean_json_string(json_text)
    data = attempt_literal_eval(cleaned)
    if data:
        return data, "Cleaned + literal_eval", "⚠️ Parsed as cleaned Python dictionary"
    
    # Step 5: Extract JSON block and retry
    json_block = extract_json_block(json_text)
    if json_block:
        try:
            data = json.loads(json_block)
            return data, "Extracted JSON block", "⚠️ Extracted JSON from mixed content"
        except:
            pass
        
        # Try cleaned extracted block
        try:
            cleaned_block = clean_json_string(json_block)
            data = json.loads(cleaned_block)
            return data, "Extracted + cleaned", "⚠️ Extracted and cleaned JSON from mixed content"
        except:
            pass
    
    return None, "Failed", None

def flatten_json(data: Any, parent_key: str = '', sep: str = '.') -> List[Tuple[str, Any, Any]]:
    """
    Recursively flatten nested JSON structure and extract entity_name, value, confidence
    
    Args:
        data: JSON data to flatten
        parent_key: Parent key path for nested structures
        sep: Separator for nested keys
    
    Returns:
        List of tuples (entity_name, value, confidence)
    """
    items = []
    
    if isinstance(data, dict):
        # Check if this is a leaf node with 'value' key (IDP format)
        if 'value' in data:
            # Extract only the final key name from the path
            entity_name = parent_key.split(sep)[-1] if parent_key else 'root'
            # Remove array indices like [0], [1] from entity name
            entity_name = re.sub(r'\[\d+\]', '', entity_name)
            
            value = data['value']
            confidence = data.get('confidence', '')
            
            # Always add row, even if value is empty or None
            items.append((entity_name, value if value is not None else '', confidence))
        else:
            # Continue flattening
            for k, v in data.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                items.extend(flatten_json(v, new_key, sep))
    
    elif isinstance(data, list):
        # Handle arrays with indexed notation
        for i, item in enumerate(data):
            new_key = f"{parent_key}[{i}]"
            items.extend(flatten_json(item, new_key, sep))
    
    else:
        # Primitive value without 'value' wrapper
        if parent_key:
            # Extract only the final key name
            entity_name = parent_key.split(sep)[-1]
            entity_name = re.sub(r'\[\d+\]', '', entity_name)
            items.append((entity_name, data if data is not None else '', ''))
    
    return items

# ============ UPDATED FUNCTION ============
def snake_to_title(snake_str: str) -> str:
    """Convert snake_case to Title Case"""
    return ' '.join(word.capitalize() for word in snake_str.split('_'))

def extract_entities(json_data: Dict) -> List[Dict[str, Any]]:
    """
    Extract entities with structured grouping from JSON
    Automatically starts extraction from payload.intents[0].data if present
    
    Args:
        json_data: Parsed JSON dictionary
    
    Returns:
        List of dictionaries with group, entity_name, value, confidence
    """
    # Navigate to payload.intents[0].data
    extraction_root = json_data
    if 'payload' in json_data:
        extraction_root = json_data['payload']
    if 'intents' in extraction_root and isinstance(extraction_root['intents'], list) and len(extraction_root['intents']) > 0:
        if 'data' in extraction_root['intents'][0]:
            extraction_root = extraction_root['intents'][0]['data']
    
    entities = []
    
    for key, val in extraction_root.items():
        # Determine group name
        if 'primary_beneficiar' in key.lower():
            group = "Primary Beneficiaries"
        elif 'contingent_beneficiar' in key.lower():
            group = "Contingent Beneficiaries"
        else:
            group = "General Information"
        
        # Handle nested list structure: {"value": [{...}, {...}], "confidence": 0.75}
        if isinstance(val, dict) and 'value' in val and isinstance(val['value'], list):
            parent_confidence = val.get('confidence', '')
            
            for record in val['value']:
                if isinstance(record, dict):
                    for field_key, field_val in record.items():
                        entity_name = snake_to_title(field_key)
                        
                        if isinstance(field_val, dict) and 'value' in field_val:
                            value = field_val.get('value', '')
                            confidence = field_val.get('confidence', parent_confidence)
                        else:
                            value = field_val if field_val is not None else ''
                            confidence = parent_confidence
                        
                        entities.append({
                            'group': group,
                            'entity_name': entity_name,
                            'value': str(value) if value != '' else '',
                            'confidence': confidence if confidence != '' else None
                        })
        
        # Handle standard {"value": "...", "confidence": 0.95}
        elif isinstance(val, dict) and 'value' in val:
            value = val.get('value', '')
            confidence = val.get('confidence', '')
            entity_name = snake_to_title(key)
            
            entities.append({
                'group': group,
                'entity_name': entity_name,
                'value': str(value) if value != '' else '',
                'confidence': confidence if confidence != '' else None
            })
        
        # Handle direct list (less common)
        elif isinstance(val, list):
            for record in val:
                if isinstance(record, dict):
                    for field_key, field_val in record.items():
                        entity_name = snake_to_title(field_key)
                        
                        if isinstance(field_val, dict) and 'value' in field_val:
                            value = field_val.get('value', '')
                            confidence = field_val.get('confidence', '')
                        else:
                            value = field_val if field_val is not None else ''
                            confidence = ''
                        
                        entities.append({
                            'group': group,
                            'entity_name': entity_name,
                            'value': str(value) if value != '' else '',
                            'confidence': confidence if confidence != '' else None
                        })
    
    return entities

# ============ UPDATED FUNCTION ============
def create_dataframe(entities: List[Dict[str, Any]], min_confidence: float = None, hide_empty: bool = False) -> pd.DataFrame:
    """
    Create pandas DataFrame from entities list with grouping
    
    Args:
        entities: List of entity dictionaries
        min_confidence: Minimum confidence threshold (optional)
        hide_empty: Hide rows with empty values
    
    Returns:
        pandas DataFrame
    """
    if not entities:
        return pd.DataFrame(columns=['group', 'entity_name', 'value', 'confidence'])
    
    df = pd.DataFrame(entities)
    
    # Filter by confidence if specified
    if min_confidence is not None:
        df = df[
            (df['confidence'].isna()) | 
            (df['confidence'] >= min_confidence)
        ]
    
    # Hide empty values if requested
    if hide_empty:
        df = df[df['value'] != '']
    
    # Reorder columns
    df = df[['group', 'entity_name', 'value', 'confidence']]
    
    return df

def get_confidence_color(confidence):
    """Return color based on confidence level"""
    if pd.isna(confidence) or confidence == '':
        return ''
    try:
        conf = float(confidence)
        if conf < 0.7:
            return 'background-color: #ffcccc'  # Red
        elif conf < 0.85:
            return 'background-color: #fff4cc'  # Yellow
        else:
            return 'background-color: #ccffcc'  # Green
    except:
        return ''

def convert_df_to_excel(df: pd.DataFrame) -> BytesIO:
    """
    Convert DataFrame to Excel file in memory with formatting
    
    Args:
        df: pandas DataFrame
    
    Returns:
        BytesIO object containing Excel file
    """
    from openpyxl.styles import PatternFill, Font, Border, Side
    
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='IDP_Data')
        worksheet = writer.sheets['IDP_Data']
        
        # Define styles
        thin_border = Border(
            left=Side(style='thin', color='999999'),
            right=Side(style='thin', color='999999'),
            top=Side(style='thin', color='999999'),
            bottom=Side(style='thin', color='999999')
        )
        header_fill = PatternFill(start_color='F0F0F0', end_color='F0F0F0', fill_type='solid')
        red_fill = PatternFill(start_color='FFCCCC', end_color='FFCCCC', fill_type='solid')
        yellow_fill = PatternFill(start_color='FFF4CC', end_color='FFF4CC', fill_type='solid')
        green_fill = PatternFill(start_color='CCFFCC', end_color='CCFFCC', fill_type='solid')
        black_font = Font(color='000000')
        bold_font = Font(bold=True, color='000000')
        
        # Style headers
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = bold_font
            cell.border = thin_border
        
        # Style data rows based on confidence
        confidence_col = None
        for idx, col in enumerate(df.columns, 1):
            if col == 'confidence':
                confidence_col = idx
                break
        
        for row_idx, row in enumerate(worksheet.iter_rows(min_row=2, max_row=worksheet.max_row), 2):
            confidence_val = df.iloc[row_idx - 2]['confidence'] if 'confidence' in df.columns else None
            
            # Determine fill color based on confidence
            fill = None
            if confidence_val is not None and confidence_val != '':
                try:
                    conf = float(confidence_val)
                    if conf < 0.7:
                        fill = red_fill
                    elif conf < 0.85:
                        fill = yellow_fill
                    else:
                        fill = green_fill
                except:
                    pass
            
            # Apply styling to all cells in row
            for cell in row:
                cell.border = thin_border
                cell.font = black_font
                if fill:
                    cell.fill = fill
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    output.seek(0)
    return output

def convert_df_to_csv(df: pd.DataFrame) -> str:
    """
    Convert DataFrame to CSV string
    
    Args:
        df: pandas DataFrame
    
    Returns:
        CSV string
    """
    return df.to_csv(index=False)

# Main UI
st.title("📄 IDP JSON to Excel Converter")
st.markdown("""
**Instructions:**
1. Paste your raw JSON output from IDP system OR upload a JSON file
2. Click "Process JSON" to extract entities
3. Review the structured table and download as Excel or CSV
""")

st.divider()

# Input section
col1, col2 = st.columns([2, 1])

with col1:
    json_input = st.text_area(
        "Paste JSON here:",
        height=300,
        placeholder='{"contract_or_policy_number": {"value": "CT60010541", "confidence": 0.95}}'
    )

with col2:
    uploaded_file = st.file_uploader(
        "Or upload JSON file:",
        type=['json'],
        help="Upload a .json file"
    )
    
    st.markdown("---")
    
    # Options
    filter_confidence = st.checkbox(
        "Remove low confidence fields (< 0.8)",
        value=False
    )

# Process button
process_button = st.button("🚀 Process JSON", type="primary", use_container_width=True)

# Processing logic
if process_button:
    # Determine input source
    json_text = None
    
    if uploaded_file is not None:
        json_text = uploaded_file.read().decode('utf-8')
    elif json_input.strip():
        json_text = json_input
    else:
        st.warning("⚠️ Please provide JSON input (paste or upload file)")
        st.stop()
    
    # Parse JSON with robust fallback
    try:
        with st.spinner("Parsing JSON..."):
            json_data, parse_method, warning_msg = parse_json_safely(json_text)
            
            if json_data is None:
                st.error("❌ Unable to parse JSON after trying multiple methods. Please check your file format.")
                with st.expander("🔍 Debugging Info"):
                    st.code(json_text[:500], language="text")
                st.stop()
            
            # Show parsing method and warning if applicable
            if warning_msg:
                st.warning(warning_msg)
            
            st.info(f"✓ Parsing method: **{parse_method}**")
            
    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")
        st.stop()
    
    # Extract entities
    try:
        with st.spinner("Extracting entities..."):
            entities = extract_entities(json_data)
            
            if not entities:
                st.warning("⚠️ No entities extracted. Check your JSON structure.")
                st.stop()
            
            # Create DataFrame
            min_conf = 0.8 if filter_confidence else None
            df = create_dataframe(entities, min_confidence=min_conf, hide_empty=False)
            
            if df.empty:
                st.warning("⚠️ No entities match the criteria.")
                st.stop()
            
            # Store in session state
            st.session_state['df'] = df
            st.session_state['processed'] = True
            
    except Exception as e:
        st.error(f"❌ Error processing JSON: {str(e)}")
        st.stop()

# ============ UPDATED DISPLAY SECTION ============
if st.session_state.get('processed', False) and 'df' in st.session_state:
    df = st.session_state['df']
    
    st.success(f"✅ Successfully extracted {len(df)} entities")
    
    st.divider()
    
    # Summary Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Entities", len(df))
    with col2:
        total_groups = df['group'].nunique()
        st.metric("Total Groups", total_groups)
    with col3:
        avg_conf = df['confidence'].dropna().mean() if not df['confidence'].dropna().empty else 0
        st.metric("Average Confidence", f"{avg_conf:.2%}" if avg_conf > 0 else "N/A")
    
    st.divider()
    
    # Filtering Options
    st.subheader("🔧 Filter Options")
    col1, col2, col3, col4 = st.columns([2, 2, 2, 2])
    
    with col1:
        groups = ['All'] + sorted(df['group'].unique().tolist())
        selected_group = st.selectbox("Filter by Group", groups)
    
    with col2:
        conf_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.0, 0.05)
    
    with col3:
        hide_empty = st.checkbox("Hide Empty Values", value=False)
    
    with col4:
        search_term = st.text_input("🔍 Search", placeholder="Search...")
    
    # Apply filters
    display_df = df.copy()
    
    if selected_group != 'All':
        display_df = display_df[display_df['group'] == selected_group]
    
    if conf_threshold > 0:
        display_df = display_df[
            (display_df['confidence'].isna()) | 
            (display_df['confidence'] >= conf_threshold)
        ]
    
    if hide_empty:
        display_df = display_df[display_df['value'] != '']
    
    if search_term:
        mask = (
            display_df['entity_name'].str.contains(search_term, case=False, na=False) |
            display_df['value'].str.contains(search_term, case=False, na=False) |
            display_df['group'].str.contains(search_term, case=False, na=False)
        )
        display_df = display_df[mask]
    
    st.divider()
    
    # Display table with styling
    def style_confidence(row):
        conf = row['confidence']
        if pd.isna(conf) or conf == '':
            return ['color: black; border: 1px solid #ddd'] * len(row)
        try:
            conf_val = float(conf)
            if conf_val < 0.7:
                color = 'background-color: #ffcccc; color: black; border: 1px solid #ddd'
            elif conf_val < 0.85:
                color = 'background-color: #fff4cc; color: black; border: 1px solid #ddd'
            else:
                color = 'background-color: #ccffcc; color: black; border: 1px solid #ddd'
            return [color] * len(row)
        except:
            return ['color: black; border: 1px solid #ddd'] * len(row)
    
    styled_df = display_df.style.apply(style_confidence, axis=1)
    styled_df = styled_df.set_table_styles([
        {'selector': 'th', 'props': [('border', '2px solid #333'), ('color', 'black'), ('background-color', '#f0f0f0')]},
        {'selector': 'td', 'props': [('border', '1px solid #999')]},
        {'selector': 'table', 'props': [('border-collapse', 'collapse'), ('border', '2px solid #333')]},
        {'selector': '', 'props': [('border', '1px solid #999')]}
    ])
    
    # Add scrollable container with visible scrollbars
    st.markdown("""
        <style>
        .scrollable-table {
            max-height: 600px;
            max-width: 100%;
            overflow: auto;
            border: 2px solid #333;
        }
        .scrollable-table::-webkit-scrollbar {
            width: 12px;
            height: 12px;
        }
        .scrollable-table::-webkit-scrollbar-track {
            background: #f1f1f1;
        }
        .scrollable-table::-webkit-scrollbar-thumb {
            background: #888;
            border-radius: 6px;
        }
        .scrollable-table::-webkit-scrollbar-thumb:hover {
            background: #555;
        }
        table {
            border-collapse: collapse !important;
            width: 100% !important;
        }
        th, td {
            border: 1px solid #999 !important;
            padding: 8px !important;
            white-space: nowrap !important;
        }
        th {
            background-color: #f0f0f0 !important;
            font-weight: bold !important;
            position: sticky !important;
            top: 0 !important;
            z-index: 10 !important;
        }
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown(f'<div class="scrollable-table">{styled_df.to_html(escape=False)}</div>', unsafe_allow_html=True)
    
    st.divider()
    
    # Download section
    st.subheader("📥 Download Options")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        download_filename = st.text_input(
            "Excel filename (without extension):",
            value="idp_extracted_data",
            help="Enter the filename for your Excel export"
        )
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        # Excel download
        excel_data = convert_df_to_excel(df)
        st.download_button(
            label="📊 Download Excel",
            data=excel_data,
            file_name=f"{download_filename}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    
    with col2:
        # CSV download
        csv_data = convert_df_to_csv(df)
        st.download_button(
            label="📄 Download CSV",
            data=csv_data,
            file_name="idp_extracted_data.csv",
            mime="text/csv",
            use_container_width=True
        )

# Footer
st.divider()
st.caption("Built with Streamlit | IDP JSON Post-Processing Tool")
