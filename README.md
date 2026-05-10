# InsightPilot 🚀

InsightPilot is an AI-powered Customer Complaint Rate (CCR) analysis and insights generation tool. It automatically fetches real-time user feedback from major app stores and forums, and utilizes DeepSeek's advanced reasoning models to generate professional Product Manager-level insights reports.

## ✨ Features

- **Multi-Source Data Fetching**: Supports real-time scraping from App Store, Google Play Store, and Reddit without requiring login cookies.
- **DeepSeek Reasoner Integration**: Powered by DeepSeek-R1 (Reasoner) for deep, logical analysis of user pain points.
- **Professional PM Reports**: Automatically generates Capability Maps, Boundary Matrices, and Product Backlogs.
- **Export to PDF**: One-click pristine PDF export with perfectly formatted tables and Markdown.

## 🛠️ Installation (Local)

1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/insightpilot.git
   cd insightpilot
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure your API Key:
   Create a `.env` file in the root directory and add your DeepSeek API key:
   ```toml
   DEEPSEEK_API_KEY=your_api_key_here
   DEEPSEEK_BASE_URL=https://api.deepseek.com
   DEEPSEEK_MODEL=deepseek-reasoner
   ```

4. Run the app:
   ```bash
   streamlit run app.py
   ```

## 🌐 Deployment (Streamlit Community Cloud)

1. Push this repository to your GitHub account.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and log in with your GitHub account.
3. Click **New app** and select this repository.
4. Set the main file path to `app.py`.
5. Go to **Advanced settings** (or **Settings > Secrets**) and add the contents of your `.env` file there.
6. Click **Deploy**!

## 📄 License

MIT License