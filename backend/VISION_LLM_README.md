# Vision LLM Integration for Grafana Dashboard Analysis

This enhancement adds direct Vision LLM processing capabilities to the Grafana dashboard analysis system, allowing you to bypass OCR entirely and use advanced vision models like GPT-4 Vision or Gemini Vision to analyze dashboard screenshots directly.

## 🚀 New Features

### Vision LLM Processing
- **GPT-4 Vision**: Uses OpenAI's GPT-4 with vision capabilities
- **Gemini Vision**: Uses Google's Gemini Pro Vision model  
- **Intelligent Fallback**: Falls back to traditional OCR if Vision LLM fails
- **Structured Analysis**: Extracts widget data in standardized JSON format
- **High Accuracy**: More accurate than OCR-based text extraction

## 🛠️ Setup Instructions

### 1. Environment Variables

Set up API keys for the Vision LLM services you want to use:

#### For OpenAI GPT-4 Vision:
```bash
# Windows PowerShell
$env:OPENAI_API_KEY="your-openai-api-key-here"

# Windows Command Prompt
set OPENAI_API_KEY=your-openai-api-key-here

# Linux/Mac
export OPENAI_API_KEY="your-openai-api-key-here"
```

#### For Google Gemini Vision:
```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your-gemini-api-key-here"

# Windows Command Prompt  
set GEMINI_API_KEY=your-gemini-api-key-here

# Linux/Mac
export GEMINI_API_KEY="your-gemini-api-key-here"
```

### 2. Install Dependencies

Make sure you have the required packages:

```bash
cd backend
pip install -r requirements.txt
```

The system will automatically use:
- **OpenAI GPT-4 Vision** if `OPENAI_API_KEY` is set
- **Google Gemini Vision** if `GEMINI_API_KEY` is set  
- **Fallback to OCR** if no Vision API keys are available

### 3. Test the Setup

Run the test script to verify everything is working:

```bash
cd backend
python test_vision_llm.py
```

## 📖 Usage

### Direct Vision LLM Processing

The system now has three processing modes:

1. **Vision LLM Only** (`use_vision_llm=True, use_google_vision=False`)
2. **Vision LLM with OCR Fallback** (`use_vision_llm=True, use_google_vision=True`) **[Recommended]**
3. **OCR Only** (`use_vision_llm=False, use_google_vision=True`)

### Code Example

```python
from multi_widget_detector import MultiWidgetDetector
import cv2

# Initialize with Vision LLM enabled
detector = MultiWidgetDetector(
    config={
        "min_widget_area": 1500,
        "ocr_confidence_threshold": 60
    },
    use_google_vision=True,  # OCR fallback
    use_vision_llm=True      # Enable Vision LLM
)

# Load your dashboard screenshot
image = cv2.imread("dashboard.png")

# Process with Vision LLM
widgets = detector.process_screenshot(image, "Infrastructure")

# Results are extracted widgets with structured data
for widget in widgets:
    print(f"Widget: {widget.widget_name}")
    print(f"Value: {widget.current_value}")
    print(f"Trend: {widget.trend}")
    print(f"Status: {widget.status}")
```

## 🔧 API Configuration

### OpenAI GPT-4 Vision
- **Model**: `gpt-4o` (GPT-4 with vision)
- **Max Tokens**: 2000
- **Temperature**: 0.1 (for consistent results)
- **Cost**: ~$0.01 per 1K tokens + image processing fees

### Google Gemini Vision  
- **Model**: `gemini-pro-vision`
- **Max Tokens**: 2000
- **Temperature**: 0.1
- **Cost**: Usage-based pricing

## 📊 What Gets Extracted

The Vision LLM analyzes dashboard screenshots and extracts:

- **Widget Name**: Identifies panel/widget titles
- **Current Values**: Numerical values with units (75%, 6.2 GB, etc.)
- **Trends**: Visual trend analysis (Rising, Falling, Stable, Critical)
- **Status**: Operational status (Normal, Warning, Critical)
- **Min/Max Values**: Range information when visible
- **Timestamps**: Spike times or temporal information
- **Comments**: Additional observations
- **Categories**: Infrastructure, System, Network, Database, etc.

## 🎯 Advantages Over OCR

| Feature | Vision LLM | Traditional OCR |
|---------|------------|-----------------|
| **Accuracy** | Very High | Medium |
| **Context Understanding** | Excellent | Limited |
| **Graph Analysis** | Can interpret trends | Cannot analyze graphs |
| **Color Interpretation** | Understands alerts | Cannot interpret colors |
| **Layout Understanding** | Comprehensive | Limited |
| **Error Tolerance** | High | Low with poor image quality |

## 🚦 Processing Flow

```
Screenshot Input
       ↓
Vision LLM Enabled? → YES → Send to GPT-4/Gemini → Parse JSON Response
       ↓                                                    ↓
       NO                                              Success? → Return Widgets
       ↓                                                    ↓
Traditional OCR Pipeline                                     NO
       ↓                                                    ↓
Region Detection → OCR → Text Analysis → LLM Processing → Fallback to OCR
```

## 🔍 Troubleshooting

### Common Issues

1. **No API Keys Found**
   ```
   ❌ No Vision LLM API keys found!
   ```
   **Solution**: Set `OPENAI_API_KEY` or `GEMINI_API_KEY` environment variables

2. **API Authentication Failed**
   ```
   OpenAI Vision API error: 401 - Invalid API key
   ```
   **Solution**: Verify your API key is correct and active

3. **Rate Limiting**
   ```
   OpenAI Vision API error: 429 - Rate limit exceeded
   ```
   **Solution**: Wait and retry, or upgrade your API plan

4. **Image Too Large**
   ```
   Image size exceeds API limits
   ```
   **Solution**: The system automatically resizes images, but very large images may need manual resizing

### Debug Mode

Enable verbose logging by setting:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📈 Performance Considerations

- **Processing Time**: Vision LLM takes 3-10 seconds per image vs 1-2 seconds for OCR
- **Accuracy**: Significantly higher accuracy, especially for complex dashboards
- **Cost**: API costs per request (~$0.01-0.05 per dashboard)
- **Reliability**: More robust to image quality issues

## 🔄 Migration from OCR-Only

If you're upgrading from the OCR-only version:

1. **Install new dependencies**: `pip install -r requirements.txt`
2. **Set API keys**: Choose OpenAI or Gemini
3. **Update initialization**: Add `use_vision_llm=True`
4. **Test thoroughly**: Run `test_vision_llm.py`
5. **Monitor costs**: Vision APIs have usage charges

## 📋 Best Practices

1. **Use high-quality screenshots** (1080p or higher recommended)
2. **Set appropriate API timeouts** (30 seconds recommended)
3. **Monitor API usage** to control costs
4. **Keep OCR as fallback** for reliability
5. **Cache results** to avoid redundant API calls
6. **Use structured prompts** for consistent results

## 🎉 Getting Started

1. Clone/update your repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set your API key: `$env:OPENAI_API_KEY="your-key"`
4. Run test: `python test_vision_llm.py`
5. Process real dashboards with the enhanced system!

---

**🔗 Integration Points:**
- `main.py`: FastAPI endpoints now use Vision LLM by default
- `structured_data_processor.py`: Batch processing with Vision LLM
- `multi_widget_detector.py`: Core Vision LLM implementation

**💡 Pro Tip**: Vision LLM works best with clean, high-contrast dashboard screenshots. For optimal results, use light themes and ensure text is clearly readable.
