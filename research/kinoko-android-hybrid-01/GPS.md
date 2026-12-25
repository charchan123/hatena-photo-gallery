# 実測へ進む条件

合成はアプリのHandlerが生成する。実GPSは位置用の前景サービスで LocationManager のGPS_PROVIDERに5秒・最小距離0を要求。頻度は保証されない。端末設定、衛星受信、機種、OS電力制御ごとに配送停止・遅延・断続を別途確認する。実測にはロックを追加しない。プロバイダ側の測位・配送を保証せず電力増の根拠も得られていないため。

11では単点通知。12以降のリスト通知は標準実装が古い順に単点通知へ渡す。Fix.tick は測位時の elapsedRealtimeNanos をmsに変換。受信時のelapsedRealtimeとの差の最大値と5秒超件数をRAMに出す。順序逆転・重複・開始前・未来・20秒超は採用しない。正確な時刻の点を同時に受けても測位時刻順の差で速度・区間を判定。7.5秒超の空白、精度不良、信号復帰で区間を分け、間の距離を加算しない。大幅に遅れたバッチを救済するための鮮度緩和はしない。測位直後の実際の時刻と受信時を混同しない。

後続で屋外の公開試験環境に限り、点灯→消灯→他アプリ→LUMIX Sync/Labの順に、受信・測位間隔、除外理由、区間、電池・熱を端末上で比較。合成が失敗した端末では先に切り分け。実測はコピー・途中保存なし、プロセス停止で消失。受信した場所や探索時刻を外へ出さない。安全な帰還に依存しない。

[Location](https://developer.android.com/reference/android/location/Location) ／ [LocationListener](https://developer.android.com/reference/android/location/LocationListener) ／ [LocationManager](https://developer.android.com/reference/android/location/LocationManager)
