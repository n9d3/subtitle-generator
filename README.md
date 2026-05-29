# Subtitle Term Corrector

這個專案會把影片轉成字幕檔，從 PPT 中抽取專業術語語料表，再用 AI 依照語料表校正字幕中的用詞。

## 功能

- 使用 `faster-whisper` 將影片或音訊轉成 `.srt`
- 使用 AI 從 `.pptx` 提取專業術語、老師／講者人名、課名、系所、縮寫與易誤辨詞
- 使用術語語料表校正字幕文字，並保留原本 `.srt` 時間軸

## 安裝

```bash
cd /Users/drew/subtitle-term-corrector
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

接著在專案根目錄的 `.env` 填入：

```bash
OPENAI_API_KEY=你的_api_key
OPENAI_MODEL=gpt-4o-mini
```

## 一次跑完整流程

```bash
subtitle-term-corrector pipeline input/video.mp4 input/slides.pptx --language zh
```

影片和 PPT 可以放在任意資料夾，只要指令中的路徑指到正確檔案即可；慣例上可放在 `input/` 下面。完整流程會先從 PPT 抽取詞彙表，再完整跑完 Whisper 轉錄並輸出 `raw.srt`，最後才使用詞彙表校正字幕並輸出 `corrected.srt`。校正會以台大課程影片為語境，優先修正錯別字、明顯 ASR 誤辨、老師／講者人名、作者、課名、系所與校內單位等專有名詞；詞彙表只作參考，不會刻意把正確的一般詞改成 PPT 術語。

未指定 `--output-dir` 時，輸出資料夾會依照影片檔名自動命名。例如 `input/video.mp4` 會輸出到 `output/video/`。

可用 `--correction-batch-size` 調整 Whisper 完成後每次送 AI 校正的字幕句數，例如每 50 句校正一次：

```bash
subtitle-term-corrector pipeline input/video.mp4 input/slides.pptx --language zh --correction-batch-size 50
```

也可以手動指定輸出資料夾：

```bash
subtitle-term-corrector pipeline input/video.mp4 input/slides.pptx --language zh --output-dir output/custom-name
```

輸出檔案：

- `output/video/raw.srt`：Whisper 原始字幕
- `output/video/glossary.json`：從 PPT 抽出的術語語料表
- `output/video/corrected.srt`：依照術語語料表分批校正後的字幕

## 分步執行

先轉字幕：

```bash
subtitle-term-corrector transcribe input/video.mp4 --language zh --output output/raw.srt
```

再從 PPT 抽取術語：

```bash
subtitle-term-corrector extract-terms input/slides.pptx --output output/glossary.json
```

最後校正字幕：

```bash
subtitle-term-corrector correct-srt output/raw.srt output/glossary.json --output output/corrected.srt
```

## 備註

- 第一次執行 `faster-whisper` 會下載模型，時間會依模型大小與網路速度而不同。
- `--whisper-model` 預設為 `medium`，可改成 `small` 加快速度，或 `large-v3` 提升品質。
- 目前 PPT 解析支援 `.pptx`，舊版 `.ppt` 建議先轉成 `.pptx`。
