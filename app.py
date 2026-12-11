import os
import json
import tempfile
from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI

app = Flask(__name__)

# Render 환경 변수에서 OPENAI_API_KEY를 자동으로 불러옵니다.
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>AI 가짜 전화 예약기</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body {
            background-color: #121212;
            color: #ffffff;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            overflow: hidden;
        }
        .container {
            width: 100%;
            max-width: 420px;
            height: 100vh;
            max-height: 850px;
            background: #1e1e24;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 40px 24px;
            position: relative;
            box-shadow: 0 20px 50px rgba(0,0,0,0.5);
        }
        @media (min-width: 450px) {
            .container { height: 90vh; border-radius: 36px; border: 4px solid #333; }
        }
        .header { text-align: center; margin-top: 20px; }
        .header h1 { font-size: 24px; font-weight: 700; margin-bottom: 8px; }
        .header p { font-size: 14px; color: #a0a0b0; line-height: 1.5; }
        
        .status-box {
            background: #2a2a35;
            border-radius: 20px;
            padding: 24px;
            text-align: center;
            margin: 20px 0;
            min-height: 160px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }
        .status-text { font-size: 16px; color: #e0e0e0; margin-bottom: 12px; }
        .timer-display { font-size: 36px; font-weight: 800; color: #4ade80; font-variant-numeric: tabular-nums; }
        .caller-preview { font-size: 15px; color: #94a3b8; margin-top: 8px; }

        .mic-section { display: flex; flex-direction: column; align-items: center; margin-bottom: 30px; }
        .mic-btn {
            width: 84px;
            height: 84px;
            border-radius: 50%;
            border: none;
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            color: white;
            font-size: 32px;
            cursor: pointer;
            box-shadow: 0 10px 25px rgba(37, 99, 235, 0.5);
            transition: all 0.2s ease;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        .mic-btn.recording {
            background: linear-gradient(135deg, #ef4444, #dc2626);
            box-shadow: 0 0 0 12px rgba(239, 68, 68, 0.25);
            animation: pulse 1.2s infinite;
        }
        .mic-btn:disabled { background: #4b5563; box-shadow: none; cursor: not-allowed; }
        .mic-hint { margin-top: 14px; font-size: 13px; color: #9ca3af; }

        @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.06); }
            100% { transform: scale(1); }
        }

        /* 수신 화면 및 통화 중 화면 오버레이 */
        .call-screen {
            position: absolute;
            top: 0; left: 0; width: 100%; height: 100%;
            background: linear-gradient(180deg, #1f2937 0%, #0f172a 100%);
            display: none;
            flex-direction: column;
            justify-content: space-between;
            padding: 70px 30px 60px;
            z-index: 100;
            border-radius: inherit;
        }
        .call-screen.active { display: flex; }
        .caller-info { text-align: center; }
        .avatar {
            width: 96px; height: 96px;
            border-radius: 50%;
            background: #334155;
            margin: 0 auto 20px;
            display: flex; justify-content: center; align-items: center;
            font-size: 40px; font-weight: bold; color: #f8fafc;
        }
        .caller-name { font-size: 34px; font-weight: 700; margin-bottom: 8px; }
        .call-state { font-size: 16px; color: #94a3b8; }

        .call-actions {
            display: flex;
            justify-content: space-around;
            align-items: center;
            width: 100%;
        }
        .action-wrap { display: flex; flex-direction: column; align-items: center; gap: 10px; }
        .action-btn {
            width: 72px; height: 72px;
            border-radius: 50%;
            border: none;
            color: white;
            font-size: 28px;
            cursor: pointer;
            display: flex; justify-content: center; align-items: center;
        }
        .btn-decline { background-color: #ef4444; }
        .btn-accept { background-color: #22c55e; animation: shake 1.5s infinite; }
        .action-label { font-size: 13px; color: #cbd5e1; }

        @keyframes shake {
            0%, 100% { transform: rotate(0deg); }
            20% { transform: rotate(-12deg); }
            40% { transform: rotate(12deg); }
            60% { transform: rotate(-12deg); }
            80% { transform: rotate(12deg); }
        }
    </style>
</head>
<body>

<div class="container">
    <div class="header">
        <h1>📞 AI 가짜 전화 예약</h1>
        <p>버튼을 누르고 원하는 시간과 발신자를 말하세요.<br>예: <b>"3분 뒤에 엄마한테 전화 오게 해줘"</b></p>
    </div>

    <div class="status-box">
        <div class="status-text" id="statusText">대기 중입니다. 마이크를 눌러 말씀해 주세요.</div>
        <div class="timer-display" id="timerDisplay" style="display:none;">00:00</div>
        <div class="caller-preview" id="callerPreview"></div>
    </div>

    <div class="mic-section">
        <button class="mic-btn" id="micBtn">🎤</button>
        <div class="mic-hint" id="micHint">누르면 녹음 시작 / 다시 누르면 전송</div>
    </div>

    <!-- 전화 수신 및 통화 화면 -->
    <div class="call-screen" id="callScreen">
        <div class="caller-info">
            <div class="avatar" id="callerAvatar">엄</div>
            <div class="caller-name" id="callerNameDisplay">엄마</div>
            <div class="call-state" id="callStateDisplay">휴대전화 수신 중...</div>
        </div>

        <!-- 수신 대기 버튼 (거절 / 수락) -->
        <div class="call-actions" id="incomingActions">
            <div class="action-wrap">
                <button class="action-btn btn-decline" onclick="endCall()">✕</button>
                <span class="action-label">거절</span>
            </div>
            <div class="action-wrap">
                <button class="action-btn btn-accept" onclick="acceptCall()">📞</button>
                <span class="action-label">수락</span>
            </div>
        </div>

        <!-- 통화 중 버튼 (종료) -->
        <div class="call-actions" id="activeActions" style="display:none; justify-content: center;">
            <div class="action-wrap">
                <button class="action-btn btn-decline" onclick="endCall()">✕</button>
                <span class="action-label">통화 종료</span>
            </div>
        </div>
    </div>
</div>

<script>
    let mediaRecorder;
    let audioChunks = [];
    let isRecording = false;
    let countdownInterval = null;
    let callDurationInterval = null;
    let audioCtx = null;
    let ringtoneInterval = null;

    const micBtn = document.getElementById('micBtn');
    const micHint = document.getElementById('micHint');
    const statusText = document.getElementById('statusText');
    const timerDisplay = document.getElementById('timerDisplay');
    const callerPreview = document.getElementById('callerPreview');

    // 브라우저 오디오 컨텍스트 활성화 (벨소리 재생용)
    function initAudioContext() {
        if (!audioCtx) {
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        if (audioCtx.state === 'suspended') {
            audioCtx.resume();
        }
    }

    // Web Audio API로 스마트폰 기본 벨소리 합성
    function playRingtoneOnce() {
        if (!audioCtx) return;
        const notes = [523.25, 659.25, 783.99, 1046.50, 783.99, 1046.50]; // C5, E5, G5, C6, G5, C6
        const times = [0, 0.15, 0.3, 0.45, 0.7, 0.85];
        
        notes.forEach((freq, idx) => {
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, audioCtx.currentTime + times[idx]);
            
            gain.gain.setValueAtTime(0.001, audioCtx.currentTime + times[idx]);
            gain.gain.exponentialRampToValueAtTime(0.3, audioCtx.currentTime + times[idx] + 0.03);
            gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + times[idx] + 0.25);

            osc.connect(gain);
            gain.connect(audioCtx.destination);
            osc.start(audioCtx.currentTime + times[idx]);
            osc.stop(audioCtx.currentTime + times[idx] + 0.26);
        });
    }

    function startRingtone() {
        initAudioContext();
        playRingtoneOnce();
        ringtoneInterval = setInterval(playRingtoneOnce, 2500);
        if (navigator.vibrate) {
            navigator.vibrate([1000, 1000, 1000, 1000]);
        }
    }

    function stopRingtone() {
        if (ringtoneInterval) {
            clearInterval(ringtoneInterval);
            ringtoneInterval = null;
        }
        if (navigator.vibrate) {
            navigator.vibrate(0);
        }
    }

    micBtn.addEventListener('click', async () => {
        initAudioContext();

        if (!isRecording) {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                audioChunks = [];

                mediaRecorder.ondataavailable = event => {
                    if (event.data.size > 0) audioChunks.push(event.data);
                };

                mediaRecorder.onstop = async () => {
                    stream.getTracks().forEach(track => track.stop());
                    const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
                    await sendAudioToServer(audioBlob);
                };

                mediaRecorder.start();
                isRecording = true;
                micBtn.classList.add('recording');
                micBtn.textContent = '⏹';
                micHint.textContent = '듣고 있습니다... 완료되면 다시 누르세요';
                statusText.textContent = '음성을 녹음하고 있습니다...';
                timerDisplay.style.display = 'none';
                callerPreview.textContent = '';
            } catch (err) {
                alert('마이크 접근 권한이 필요합니다. 브라우저 설정에서 마이크를 허용해주세요.');
            }
        } else {
            mediaRecorder.stop();
            isRecording = false;
            micBtn.classList.remove('recording');
            micBtn.textContent = '🎤';
            micBtn.disabled = true;
            micHint.textContent = 'AI가 음성을 분석 중입니다...';
            statusText.textContent = 'OpenAI로 음성 인식 및 예약 분석 중...';
        }
    });

    async function sendAudioToServer(blob) {
        const formData = new FormData();
        formData.append('audio', blob, 'command.webm');

        try {
            const response = await fetch('/process-voice', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();

            if (!response.ok || data.error) {
                throw new Error(data.error || '서버 처리 중 오류가 발생했습니다.');
            }

            scheduleCall(data.caller, data.delay_seconds, data.transcript);
        } catch (error) {
            statusText.textContent = '오류: ' + error.message;
        } finally {
            micBtn.disabled = false;
            micHint.textContent = '누르면 녹음 시작 / 다시 누르면 전송';
        }
    }

    function scheduleCall(caller, seconds, transcript) {
        if (countdownInterval) clearInterval(countdownInterval);
        
        let remaining = Math.max(1, parseInt(seconds, 10));
        statusText.textContent = `인식된 명령: "${transcript}"`;
        callerPreview.textContent = `발신자: ${caller}`;
        timerDisplay.style.display = 'block';
        updateTimerText(remaining);

        countdownInterval = setInterval(() => {
            remaining--;
            if (remaining <= 0) {
                clearInterval(countdownInterval);
                timerDisplay.style.display = 'none';
                statusText.textContent = '전화 수신 중...';
                triggerIncomingCall(caller);
            } else {
                updateTimerText(remaining);
            }
        }, 1000);
    }

    function updateTimerText(sec) {
        const m = String(Math.floor(sec / 60)).padStart(2, '0');
        const s = String(sec % 60).padStart(2, '0');
        timerDisplay.textContent = `${m}:${s}`;
    }

    function triggerIncomingCall(caller) {
        document.getElementById('callerNameDisplay').textContent = caller;
        document.getElementById('callerAvatar').textContent = caller.charAt(0);
        document.getElementById('callStateDisplay').textContent = '휴대전화 수신 중...';
        
        document.getElementById('incomingActions').style.display = 'flex';
        document.getElementById('activeActions').style.display = 'none';
        document.getElementById('callScreen').classList.add('active');
        
        startRingtone();
    }

    function acceptCall() {
        stopRingtone();
        document.getElementById('incomingActions').style.display = 'none';
        document.getElementById('activeActions').style.display = 'flex';
        
        let callSeconds = 0;
        document.getElementById('callStateDisplay').textContent = '00:00';
        
        callDurationInterval = setInterval(() => {
            callSeconds++;
            const m = String(Math.floor(callSeconds / 60)).padStart(2, '0');
            const s = String(callSeconds % 60).padStart(2, '0');
            document.getElementById('callStateDisplay').textContent = `${m}:${s}`;
        }, 1000);
    }

    function endCall() {
        stopRingtone();
        if (callDurationInterval) {
            clearInterval(callDurationInterval);
            callDurationInterval = null;
        }
        document.getElementById('callScreen').classList.remove('active');
        statusText.textContent = '통화가 종료되었습니다. 다시 예약하려면 마이크를 누르세요.';
        callerPreview.textContent = '';
    }
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/process-voice", methods=["POST"])
def process_voice():
    if not os.environ.get("OPENAI_API_KEY"):
        return jsonify({"error": "서버에 OPENAI_API_KEY 환경 변수가 설정되지 않았습니다."}), 500

    if "audio" not in request.files:
        return jsonify({"error": "오디오 파일이 전송되지 않았습니다."}), 400

    audio_file = request.files["audio"]
    temp_path = None

    try:
        # 브라우저에서 전송된 webm 오디오를 임시 파일로 저장
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as temp:
            audio_file.save(temp.name)
            temp_path = temp.name

        # 1. OpenAI Whisper API로 음성 -> 텍스트 변환
        with open(temp_path, "rb") as f:
            transcription = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                language="ko"
            )
        transcript_text = transcription.text.strip()

        if not transcript_text:
            return jsonify({"error": "음성이 인식되지 않았습니다. 다시 말씀해 주세요."}), 400

        # 2. GPT-4o-mini로 발신자 이름 및 지연 시간(초) 추출
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "너는 사용자의 음성 명령에서 가짜 전화 예약을 위한 '발신자 이름(caller)'과 "
                        "'예약 지연 시간(delay_seconds)'을 추출하는 AI다. "
                        "반드시 JSON 형식으로만 응답하라: {\"caller\": \"문자열\", \"delay_seconds\": 정수}. "
                        "발신자가 명시되지 않으면 '알 수 없음'으로, 시간이 명시되지 않으면 기본값 5(초)로 설정하라. "
                        "예: '3분 뒤에 엄마한테 전화 오게 해줘' -> {\"caller\": \"엄마\", \"delay_seconds\": 180}"
                    )
                },
                {
                    "role": "user",
                    "content": transcript_text
                }
            ]
        )

        parsed = json.loads(completion.choices[0].message.content)
        caller = parsed.get("caller", "알 수 없음")
        delay_seconds = int(parsed.get("delay_seconds", 5))

        return jsonify({
            "transcript": transcript_text,
            "caller": caller,
            "delay_seconds": delay_seconds
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)