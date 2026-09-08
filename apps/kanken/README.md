# 漢検学習アプリ 仕様・運用ガイド

## 1. 目的と対象

漢検の対義語・類義語・四字熟語などを、PCやタブレットで短時間に反復学習する家庭向けアプリ。現在は4級・5級の熟語データを中心に扱う。

## 2. 現在の出題仕様

### 対義語

- 対義語データから20問を開始時にシャッフルする。
- 正解ペア2枚と、同じ種類の別ペアから選んだ誤答2枚を表示する。
- 画面には「対義語になるカードを選ぼう」と表示する。

### 類義語

- 類義語データから20問を開始時にシャッフルする。
- 正解ペア2枚と、同じ種類の別ペアから選んだ誤答2枚を表示する。
- 画面には「類義語になるカードを選ぼう」と表示する。

### 四字熟語

- `featured=true`かつ4択完成済みの63問を出題対象とする。
- 開始時に63問をシャッフルし、1回の実行中は重複させず全問出題する。
- 4文字のうち1文字をランダムに空欄にする。
- 判定後に選択、正しい四字熟語、読み、意味を表示する。

### 共通

- ホームへ戻って再開すると、問題順をリセットして再シャッフルする。
- 回答直後は`localStorage`へ「進行中」として自動保存する。
- 最後まで回答すると「完了」、中断すると「中断」として保存する。
- きろく画面には日時、カテゴリ、正解数、回答数、誤答を表示する。

## 3. ファイル構成

- `index.html`: 画面、CSS、出題・記録ロジック。
- `source/`: 編集するCSV原本。
- `data.js`: 四字熟語の生成物。
- `pairs.js`: 対義語・類義語の生成物。
- `kanji.js`: 漢字マスタの生成物。
- `tools/`: スクレイピング、検査、生成用Python。
- `QUESTION_DATA_GUIDE.md`: 問題データ作成の詳細ルール。

生成物の`data.js`、`pairs.js`、`kanji.js`は直接編集しない。

## 4. データ構成

- `source/kanji.csv`: 4級313字、音読み、訓読み、総画数、部首。
- `source/idioms.csv`: 四字熟語、読み、意味、級、`featured`、参照URL。
- `source/idiom_choices.csv`: 各四字熟語の各位置について、正解1字と誤答3字。
- `source/idiom_choice_overrides.csv`: 自動生成した4択の手動修正版。
- `source/pairs.csv`: 対義語・類義語、級、参照URL。

`featured=true`はモジナビの4級・5級一覧に掲載された四字熟語だけに付ける。フラグがあっても、意味または4択が未完成なら出題しない。

## 5. 更新手順

通常の問題追加・修正：

```text
python apps/kanken/tools/generate_idiom_choices.py
python apps/kanken/tools/validate_data.py
python apps/kanken/tools/build_data.py
```

データ取得後も必ず検査してから生成する。検査に失敗した場合は生成物を更新しない。

### 四字熟語の取得

`tools/scrape_jitenon_idioms.py`は、四字熟語・読み・意味を取得する。4級・5級の一覧と個別ページを対象にし、リクエスト間隔は2秒とする。

### 四字熟語の4択生成

`tools/generate_idiom_choices.py`が、正解文字に対して読み、部首、画数、その他の漢字の順に誤答候補を選ぶ。自動生成だけでは妥当性を保証できないため、必要な問題は`idiom_choice_overrides.csv`で手動修正する。

### 対義語・類義語の取得

`tools/scrape_freetag_pairs.py`がFreeTagのXML問題を取得する。`cntnt1`の左側と、完成形の`cntnt2`をペアとして保存し、`-`だけの未使用行を除外する。リクエスト間隔は2秒とする。

```text
python apps/kanken/tools/scrape_freetag_pairs.py
python apps/kanken/tools/validate_data.py
python apps/kanken/tools/build_data.py
```

## 6. 参照元

- 4級漢字: [page1](https://minkan.co.jp/others/ke4/page1/)、[page2](https://minkan.co.jp/others/ke4/page2/)、[page3](https://minkan.co.jp/others/ke4/page3/)、[page4](https://minkan.co.jp/others/ke4/page4/)
- 四字熟語一覧: [モジナビ4級](https://mojinavi.com/d/list-yoji-kanken-04)、[モジナビ5級](https://mojinavi.com/d/list-yoji-kanken-05)
- 四字熟語の意味: [四字熟語辞典4級](https://yoji.jitenon.jp/cat/kyu4)、[5級](https://yoji.jitenon.jp/cat/kyu5)
- 対義語・類義語: [FreeTag](https://freetag.jp/index_kanken.html)

## 7. 今後の変更手順

### 問題を追加する

1. 参照元、級、読み、意味を確認する。
2. 該当CSVへ追加し、既存ID・熟語・ペアの重複を確認する。
3. 四字熟語は4択を自動生成し、必要なら上書きCSVで修正する。
4. 検査、生成、ブラウザ確認を行う。

### 3級へ対応する

1. 3級漢字マスタと熟語データを4級データと分けて追加する。
2. すべての問題に`level`を付ける。
3. 3級の参照元と取得スクリプトをREADMEに記録する。
4. 画面に級選択を追加し、`level`で出題を絞り込む。
5. 件数、重複、未完成問題を検査する。

### 新しい出題アプリを追加する

1. 出題形式、1回の問題数、シャッフル単位、記録形式を決める。
2. 問題データをカテゴリ別CSVとして設計する。
3. 正解、誤答、出典、級、IDを定義する。
4. 出題ロジックとデータ検査を追加する。
5. トップ画面、README、問題作成指示書を更新する。

### 読みアプリを追加する

漢字マスタの`on_yomi`と`kun_yomi`を再利用する。読み問題用の誤答候補、級、表記ルールを別途定義し、既存の熟語問題データは変更しない。

## 8. 未完了・注意点

- 4級・5級のペアデータは取得済みだが、画面上の級フィルターは未実装。
- 対義語・類義語の誤答候補は別ペアからの自動選択で、意味の近さは個別確認が必要。
- 四字熟語の4択は自動生成後に、必要な問題を手動確認する。
- 実データの件数が仕様書の記載と変わった場合は、検査結果と実データを優先して文書を更新する。
