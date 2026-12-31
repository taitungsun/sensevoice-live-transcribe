# SPEDKIT 即時字幕（Windows）

**SenseVoice Live Transcribe for Windows**

[![Version](https://img.shields.io/github/v/release/taitungsun/sensevoice-live-transcribe?label=version&color=blue)](../../releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-blue)](#需要的設備)
[![Ko-fi](https://img.shields.io/badge/Support-Ko--fi-FF5E5B?logo=ko-fi)](https://ko-fi.com/izensun)

把老師說的話即時變成螢幕上的文字，給需要搭配文字理解課堂內容的學生使用。SPEDKIT 特教工具箱的輔助工具。

![上課時的字幕畫面](docs/captions.png)

- **離線使用**：不需要網路、帳號，也不用另外下載語音模型
- **字大又清楚**：可以調整大小，切換黑底或白底
- **繁體字，有標點**：一邊說一邊顯示
- **自訂詞庫（選用）**：加入人名或專有名詞，聲音相同時會自動寫對
- **麥克風提醒**：沒有聲音時會出現紅色提示

---

## 選擇版本

| | **Windows 版**（本頁） | [Android 版](https://github.com/taitungsun/sensevoice-live-transcribe-android) |
|---|---|---|
| 適合的設備 | Windows 10 或 11 電腦 | Android 8.0 以上的手機或平板 |
| 下載 | [下載 Windows 版](https://github.com/taitungsun/sensevoice-live-transcribe/releases/latest) | [下載 Android 版](https://github.com/taitungsun/sensevoice-live-transcribe-android/releases/latest) |
| 網路 | 下載後不需要網路 | 第一次開啟時下載語音模型，之後不需要網路 |
| 字幕存檔 | 可以存成文字檔 | 不存檔 |
| 自訂詞庫 | 有 | 沒有 |

---

## 需要的設備

- 64 位元的 Windows 10 或 11
- 麥克風（離說話的人越近越準，建議用領夾式麥克風）
- 約 400 MB 的硬碟空間

---

## 第一次使用

1. 到[下載頁](https://github.com/taitungsun/sensevoice-live-transcribe/releases/latest)，下載 `.zip` 壓縮檔。
2. 在壓縮檔上按右鍵，選「解壓縮全部」。請不要直接在壓縮檔裡執行。
3. 打開解壓縮後的資料夾，按兩下 `sensevoice-live-transcribe.exe`。旁邊的 `app` 資料夾是程式的一部分，請不要刪除或搬走。
4. 如果 Windows 出現「已保護您的電腦」，是因為程式沒有購買數位簽章。確認檔案是可信任的人給您的，再按「其他資訊」→「仍要執行」。學校電腦如果不能執行，請找資訊組協助。
5. 照著畫面完成四個步驟，再按「開始使用」：閱讀使用說明、選擇麥克風、調整字的大小和顏色、試說一句話。

想重新設定時，按「設定」→「回復預設設定」。自訂詞庫會保留。

| 選擇麥克風 | 調整字的大小和顏色 |
|---|---|
| ![選擇麥克風](docs/setup-microphone.png) | ![調整字的大小和顏色](docs/setup-text.png) |

---

## 按鈕

| 按鈕 | 功能 |
|---|---|
| 停止／開始 | 暫停或繼續聽（也可以按空白鍵） |
| 縮小、放大 | 調整字的大小 |
| 黑白 | 切換黑底或白底 |
| 設定 | 選擇麥克風、自訂詞庫、回復預設設定 |
| 存檔 | 把字幕存成文字檔 |
| 清除 | 清除畫面上的字幕 |
| F11 | 全螢幕，按 Esc 離開 |

黑底時，黃色的字還在辨識，白色的字是完成的句子。白底時，藍色的字還在辨識，黑色的字是完成的句子。

---

## 自訂詞庫（選用）

不一定要設定，一般上課可以不用。有人名或專有名詞常寫錯時再加入。

1. 按「設定」→「自訂詞庫（選用）」。
2. 輸入正確的詞，例如 王曉明，再按「加入」。
3. 之後字幕聽到同樣的聲音，就會寫成「王曉明」，不會寫成「王小明」。

兩個字的詞容易改到別的字，請少用。

![自訂詞庫視窗](docs/words.png)

---

## 沒有字幕時

- 出現紅色提示：檢查麥克風是否接好、有沒有靜音，或換一支麥克風。
- 到 Windows「設定」→「隱私權與安全性」→「麥克風」，確認已開啟「允許傳統型應用程式存取您的麥克風」。

---

## 使用說明

- **為誰設計**：需要搭配文字以理解課堂內容的學生，例如聽覺障礙、學習障礙學生。
- **支援語言**：以中文為主，可夾雜簡單的英文單字。目前不支援臺語、客語和原住民族語。
- **環境設定**：請先讓任課教師知情並同意使用即時字幕。建議教師配戴無線領夾式麥克風，讓收音更清楚。
- **預期成效**：即時字幕只是一種視覺協助。請不要用來取代助聽器、電子耳、手語翻譯和聽打服務。
- **隱私宣告**：聲音只在這台電腦上處理，不需要連網，也不會留下錄音。存檔之文字可能會有私密資訊，請小心保管。
- **技術說明**：採用離線語音處理系統 SenseVoice，因此文字可能會有錯誤，若要作正式會議紀錄，請務必進行校正。
- 程式一打開就會開始聽，不用時請按「停止」或關閉程式。

---

## 把自訂詞庫給別人

打開「自訂詞庫」，按「複製全部」，把文字傳給對方。
對方打開「自訂詞庫」，在格子裡貼上，就會全部加入。

---

## 更新

關閉程式，下載新版壓縮檔並解壓縮，開啟新版確認正常後，再刪除舊資料夾。設定和自訂詞庫會保留。

---

## 移除

刪除整個資料夾即可。設定和自訂詞庫在 `%LOCALAPPDATA%\sensevoice-live-transcribe`，不需要時可以一起刪除。

---

## 系列作品

即時字幕屬於 **SPEDKIT 特教工具箱**，同系列還有：

- [SEAM 特殊教育行政管理系統](https://github.com/taitungsun/seam)
- [IST 間接服務紀錄系統](https://github.com/taitungsun/indirect-service-tracker)
- [SEIA 特殊教育鑑定評估系統](https://github.com/taitungsun/seia)

---

## 開發

從原始碼執行和打包的方式，請見 [DEVELOP.md](DEVELOP.md)。

---

## 版本資訊

各版本的更新內容請見 [Releases](../../releases)。

---

## 授權

本程式採用 [MIT 授權](LICENSE)：可以自由使用、修改和分享，請保留作者資訊。程式依現狀提供，不負擔保責任。

語音模型不屬於 MIT 授權的範圍：

- **SenseVoice Small**：作者為 [FunAudioLLM](https://github.com/FunAudioLLM/SenseVoice)（阿里巴巴集團），依 [FunASR 模型授權協議](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE)使用。協議註明模型僅供參考和學習使用，分享時須註明來源與作者，並保留模型名稱。

語音辨識程式使用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)（Apache 2.0）。其他元件的授權資訊在壓縮檔的 `app\licenses` 資料夾。

---

## 支持開發

如果這個工具對您有幫助，歡迎透過 Ko-fi 請我喝杯咖啡

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/izensun)

---

## 作者

Designed by [@izensun](https://mastodon.social/@izensun)，歡迎到 Mastodon 提供意見<br>
Built with [Claude](https://claude.ai) (Anthropic)
