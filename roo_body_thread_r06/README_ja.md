# ルー回転展示台 本体ねじ改訂 r06

r05 の肩位置・座面高さ・段間220 mm・回転部の案内と抜け止めを保ち、T36/T80 のねじを試験片 r01 のピッチ2.4 mm・山高0.8 mm・片側半径隙間0.30 mm・追加位相補正なしの形状へ置き換えた CAD 試作です。旧r05とはねじのピッチと山が異なり混用できません。新径の実印刷、保持力、荷重、摩擦、造形ばらつきによる安定性は未検証です。

## 必要数（STLは mm・倍率100%・自動向き調整なし）

| 部品 | 標準2段 | 1段増設 | 改訂した接合 |
| --- | ---: | ---: | --- |
| 01 座面 | 12 | 6 | 形状保持 |
| 02 押さえリング | 2 | 1 | T80 雌5.2 mm |
| 03 回転台 | 2 | 1 | T80 雄4.8 mm、肩面高さ26.2 mm |
| 04 固定台 | 2 | 1 | T36 雄7.2 mm・雌7.6 mm、肩面高さ72 mm |
| 05 脚 | 6 | 0 | 形状保持 |
| 06 継ぎ足し支柱 | 1 | 1 | T36 雄7.2 mm・雌7.6 mm、肩面高さ148 mm |
| 07 キャップ | 1 | 0 | T36 雌7.6 mm |
| 計 | 26 | 10 | |

08 はベアリング後付け用、T から始まるものは試験片です。r05 と同じ外形配置を使い、03・04・06の隠れる雄先端だけ短くしたので、単体STL全高は順に31.0、79.2、155.2 mmです。組立時の座面高さは69.8、289.8、509.8 mm（3段目増設時）、リング下面と座面上面の隙間は0.2 mmです。

## 組立

1. 04に05を6本、r05と同様に差し、外へ16 mm引いて位置決めする。01を6枚ずつ03へ上から差し、02を03の肩面まで右に約2回転締める。座面に0.2 mmの保持隙間が残る。
2. 下段の棚を04の案内円筒へ下ろす。06を下段04の肩面まで右に約3回転締め、その上に上段04を同じく締める。上段棚を下ろし、07を上段04へ締める。
3. 増設時は展示物をすべて降ろし、07を外してから06、04、組んだ棚、07の順に追加する。各棚は固定軸と別々に手で回す。02は棚と一緒に回る。固定ねじを意図的に緩める操作と、着座したままのがたは別の動作である。

X2D・PLA Basic・0.4 mm ノズル・積層0.20 mmは旧版と試験片の造形開始条件です。接合部は壁4周・上下面5層・Gyroid25%を初期条件としますが、r06の造形に成功した証拠ではありません。07の以前の同軸断面標本32.94 mmに対し、実STLの雌ねじ軸範囲の全方位下限～内部線分は32.175886～32.188478 mmです。以前の1.7 mmは円錐の高さを半径と誤読した値で、該当する薄肉部はありません。これらは強度値ではありません。新ねじ用の試験片と本体を同一条件で印刷してから、組立てと保持を実物で評価してください。

## 検証記録と再生成

`source/build.py` が形状原本、`checks_r06.json` が部品寸法・STL再読込・CAD干渉記録、`stl_edges_r06.json` が各STLの閉辺記録です。[寸法とがたの算定](geometry_report.md)と[独立レビュー後の追加検査](review_followup.md)を参照してください。T3/T4/T5は記載したCAD幾何範囲で検査済みで、独立再レビューは未了です。生成の離散姿勢は最大軸刻み0.06 mmで、全連続経路の保証ではありません。半径隙間の0.30 mmは形状式からの公称値です。拘束回転で肩着座時の軸方向は肩で下向き0、逆向きは式の斜面勾配1と半径隙間0.30から公称0.30 mm、局所横ずれは公称0.30 mmです。自由回転でのねじ戻しはこのがた上限の対象外です。実STLの固定位相・連続接合姿勢については、安全側の軸上限0.73 mm、横上限T36=1.27/T80=1.18 mmを別途区間検証した。傾きと遠端の上限は追加検査記録を参照してください。造形品のがたと安定性は未検証です。

Blender 5.2、manifold3d 4.0.0 を使用します。下記をリポジトリのルートで実行します。

```sh
uv pip install --target roo_body_thread_r06/.deps --python-version 3.13 --no-deps manifold3d==4.0.0
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/build.py -- --out roo_body_thread_r06 --views --beauty
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python roo_body_thread_r06/source/review_verify.py -- --root roo_body_thread_r06
python3 roo_body_thread_r06/source/assemble_review_checks.py
python3 roo_body_thread_r06/source/strip_png_metadata.py roo_body_thread_r06
python3 roo_body_thread_r06/source/verify.py
python3 -m unittest discover -s roo_body_thread_r06/tests -v
```

比較画像は左が旧r05、右がr06です。増設の旧r05三方向画像を再生成する場合は、公開済みr05の `source/build.py --beauty` からCADを作り、`source/render_extension_views.py` で旧・新CADを撮影し、`source/make_comparisons.py` で並べます。r05・試験片r01・core_v02の成功報告はそれぞれ別の記録です。T80試験片はプロファイル比較用ですが、r06本体の02外径・保持機能とは異なります。T36のr06雄とr01試験片雌は、雌が貫通でも受け部の先でねじ山が干渉するため組み合わせないでください。逆向きのr01雄とr06雌はCADの24姿勢で交差しませんが、印刷品の互換と保持力は未確認です。r05の組立説明にあるねじ回転数は適用しません。
