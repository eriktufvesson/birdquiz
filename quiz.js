// Game state
let birds = [];
let currentQuestion = 0;
let score = 0;
let correctAnswers = 0;
let timer = 0;
let timerInterval = null;
let gameMode = 'multiple';
let difficulty = null;
let questions = [];
let answered = false;
let questionStartTime = 0;
let soundEnabled = localStorage.getItem('birdQuizSound') !== 'off';

// Difficulty levels that are allowed for each game difficulty
const allowedDifficulties = {
    easy: ['easy'],
    medium: ['medium'],
    hard: ['hard'],
    mixed: ['easy', 'medium', 'hard']
};

// Display names for difficulties
const difficultyNames = {
    easy: 'LÄTT',
    medium: 'NORMAL',
    hard: 'SVÅR'
};

// Time limits per difficulty (seconds)
const timeLimits = {
    easy: 20,
    medium: 15,
    hard: 10
};

// Points multiplier per difficulty
const pointsMultiplier = {
    easy: 1,
    medium: 1.5,
    hard: 2
};

// Initialize stars background
function createStars() {
    const container = document.getElementById('stars');
    for (let i = 0; i < 100; i++) {
        const star = document.createElement('div');
        star.className = 'star';
        star.style.left = Math.random() * 100 + '%';
        star.style.top = Math.random() * 100 + '%';
        star.style.animationDelay = Math.random() * 2 + 's';
        container.appendChild(star);
    }
}

// Load birds data
async function loadBirds() {
    try {
        const response = await fetch('birds.json');
        birds = await response.json();
        updateMenuHighscore();
    } catch (error) {
        console.error('Could not load birds:', error);
    }
}

// Select difficulty (first step)
function selectDifficulty(diff) {
    difficulty = diff;
    document.getElementById('start-screen').classList.remove('active');
    document.getElementById('mode-screen').classList.add('active');
}

// Select game mode (second step, starts the game)
function selectMode(mode) {
    gameMode = mode;
    document.getElementById('mode-screen').classList.remove('active');
    startGame();
}

// Go back to difficulty selection
function goBack() {
    document.getElementById('mode-screen').classList.remove('active');
    document.getElementById('start-screen').classList.add('active');
}

// Shuffle array
function shuffleArray(array) {
    const newArray = [...array];
    for (let i = newArray.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [newArray[i], newArray[j]] = [newArray[j], newArray[i]];
    }
    return newArray;
}

// Generate quiz questions
function generateQuestions() {
    // Filter birds: must have an image (local or URL) and match difficulty
    const allowedDiffs = allowedDifficulties[difficulty];
    const eligibleBirds = birds.filter(bird =>
        (bird.image !== null || (bird.images && bird.images.length > 0)) && allowedDiffs.includes(bird.difficulty)
    );

    const shuffledBirds = shuffleArray(eligibleBirds);
    questions = shuffledBirds.slice(0, 10).map((bird, index) => {
        let type;
        if (gameMode === 'multiple') type = 'multiple';
        else if (gameMode === 'text') type = 'text';
        else type = Math.random() > 0.5 ? 'multiple' : 'text';

        // For multiple choice, use confusionSpecies from database
        let options = [];
        if (type === 'multiple') {
            // Start with confusion species from database
            const confusionSpecies = bird.confusionSpecies || [];
            options = [bird.name, ...confusionSpecies];

            // If not enough options, add random birds
            while (options.length < 4) {
                const randomBird = birds[Math.floor(Math.random() * birds.length)].name;
                if (!options.includes(randomBird)) {
                    options.push(randomBird);
                }
            }

            options = shuffleArray(options.slice(0, 4));
        }

        return {
            bird: bird,
            type: type,
            options: options
        };
    });
}

// Start game
function startGame() {
    currentQuestion = 0;
    score = 0;
    correctAnswers = 0;
    timer = 0;
    answered = false;

    generateQuestions();

    document.getElementById('start-screen').classList.remove('active');
    document.getElementById('quiz-screen').classList.add('active');

    startTimer();
    showQuestion();
}

// Start timer
function startTimer() {
    timerInterval = setInterval(() => {
        timer++;
        const minutes = Math.floor(timer / 60).toString().padStart(2, '0');
        const seconds = (timer % 60).toString().padStart(2, '0');
        document.getElementById('timer').textContent = `⏱ ${minutes}:${seconds}`;
    }, 1000);
}

// Show current question
function showQuestion() {
    answered = false;
    questionStartTime = Date.now();
    const question = questions[currentQuestion];

    // Update UI
    document.getElementById('question-counter').textContent = `FRÅGA ${currentQuestion + 1}/10`;
    document.getElementById('score-display').textContent = `POÄNG: ${score}`;

    // Update question type badge
    const badge = document.getElementById('question-type-badge');
    if (question.type === 'multiple') {
        badge.textContent = 'FLERVAL';
        badge.className = 'question-type-badge multiple';
    } else {
        badge.textContent = 'FRITEXT';
        badge.className = 'question-type-badge text';
    }

    // Update difficulty badge
    const diffBadge = document.getElementById('difficulty-badge');
    const birdDifficulty = question.bird.difficulty;
    diffBadge.textContent = difficultyNames[birdDifficulty];
    diffBadge.className = `question-type-badge difficulty-badge ${birdDifficulty}`;

    // Show bird image - use URL from images array if available, otherwise local file
    let imgSrc;
    console.log('Bird images:', question.bird);
    if (question.bird.images && question.bird.images.length > 0) {
        // Pick a random image from the images array
        const randomIndex = Math.floor(Math.random() * question.bird.images.length);
        console.log('Random index:', randomIndex);
        console.log('Selected image:', question.bird.images[randomIndex]);
        imgSrc = question.bird.images[randomIndex];
    } else {
        console.log('Using local image:', question.bird.image);
        imgSrc = `bird_images/${question.bird.image}`;
    }
    document.getElementById('bird-image').src = imgSrc;

    // Show appropriate input method
    const optionsContainer = document.getElementById('options-container');
    const textContainer = document.getElementById('text-input-container');
    const feedback = document.getElementById('feedback');
    const nextBtn = document.getElementById('next-btn');

    feedback.className = 'feedback';
    feedback.textContent = '';
    nextBtn.classList.remove('visible');

    if (question.type === 'multiple') {
        optionsContainer.style.display = 'grid';
        textContainer.style.display = 'none';

        optionsContainer.innerHTML = question.options.map(opt =>
            `<button class="option-btn" onclick="checkAnswer('${opt}')">${opt}</button>`
        ).join('');
    } else {
        optionsContainer.style.display = 'none';
        textContainer.style.display = 'block';
        const textInput = document.getElementById('text-input');
        textInput.value = '';
        textInput.focus();
    }
}

// Normalize string for comparison
function normalizeString(str) {
    return str.toLowerCase()
        .trim()
        .replace(/å/g, 'a')
        .replace(/ä/g, 'a')
        .replace(/ö/g, 'o')
        .replace(/é/g, 'e')
        .replace(/\s+/g, ' ');
}

// Check if answer is close enough (fuzzy match)
// Returns: 'exact', 'close', or 'wrong'
function isCloseMatch(input, correct) {
    const normalizedInput = normalizeString(input);
    const normalizedCorrect = normalizeString(correct);

    // Exact match
    if (normalizedInput === normalizedCorrect) return 'exact';

    // Levenshtein distance for typos (allow ~20% errors)
    const distance = levenshteinDistance(normalizedInput, normalizedCorrect);
    const threshold = Math.max(1, Math.floor(normalizedCorrect.length * 0.2));

    if (distance <= threshold) return 'close';
    return 'wrong';
}

// Levenshtein distance
function levenshteinDistance(a, b) {
    const matrix = [];
    for (let i = 0; i <= b.length; i++) {
        matrix[i] = [i];
    }
    for (let j = 0; j <= a.length; j++) {
        matrix[0][j] = j;
    }
    for (let i = 1; i <= b.length; i++) {
        for (let j = 1; j <= a.length; j++) {
            if (b.charAt(i - 1) === a.charAt(j - 1)) {
                matrix[i][j] = matrix[i - 1][j - 1];
            } else {
                matrix[i][j] = Math.min(
                    matrix[i - 1][j - 1] + 1,
                    matrix[i][j - 1] + 1,
                    matrix[i - 1][j] + 1
                );
            }
        }
    }
    return matrix[b.length][a.length];
}

// Check answer
function checkAnswer(answer) {
    if (answered) return;
    answered = true;

    const question = questions[currentQuestion];

    // For text input: 'exact', 'close', or 'wrong'
    // For multiple choice: 'exact' or 'wrong'
    let matchResult;
    if (question.type === 'text') {
        matchResult = isCloseMatch(answer, question.bird.name);
    } else {
        matchResult = answer === question.bird.name ? 'exact' : 'wrong';
    }

    const isCorrect = matchResult === 'exact' || matchResult === 'close';

    // Use the bird's difficulty for scoring, not the game difficulty
    const birdDifficulty = question.bird.difficulty;
    const timeTaken = (Date.now() - questionStartTime) / 1000;
    const timeLimit = timeLimits[birdDifficulty];
    const timeBonus = Math.max(0, Math.floor((timeLimit - timeTaken) * 10));

    const feedback = document.getElementById('feedback');
    let delay;

    // Text answers get bonus: exact = 1.5x, close = 1.25x, multiple choice = 1x
    const isTextQuestion = question.type === 'text';
    let typeMultiplier = 1;
    if (isTextQuestion && matchResult === 'exact') {
        typeMultiplier = 1.5;
    } else if (isTextQuestion && matchResult === 'close') {
        typeMultiplier = 1.25;
    }

    if (matchResult === 'exact') {
        const basePoints = 100;
        const questionScore = Math.floor((basePoints + timeBonus) * pointsMultiplier[birdDifficulty] * typeMultiplier);
        score += questionScore;
        correctAnswers++;

        feedback.textContent = `RÄTT! +${questionScore} POÄNG`;
        feedback.className = 'feedback correct';
        playSound('correct');
        delay = 1000;
    } else if (matchResult === 'close') {
        const basePoints = 100;
        const questionScore = Math.floor((basePoints + timeBonus) * pointsMultiplier[birdDifficulty] * typeMultiplier);
        score += questionScore;
        correctAnswers++;

        feedback.textContent = `GODKÄNT! +${questionScore} POÄNG (${question.bird.name})`;
        feedback.className = 'feedback correct';
        playSound('correct');
        delay = 3000;
    } else {
        feedback.textContent = `FEL! Det var: ${question.bird.name}`;
        feedback.className = 'feedback wrong';
        playSound('wrong');
        delay = 3000;
    }

    // Update score display
    document.getElementById('score-display').textContent = `POÄNG: ${score}`;

    // Highlight correct/wrong for multiple choice
    if (question.type === 'multiple') {
        const buttons = document.querySelectorAll('.option-btn');
        buttons.forEach(btn => {
            btn.disabled = true;
            if (btn.textContent === question.bird.name) {
                btn.classList.add('correct');
            } else if (btn.textContent === answer) {
                btn.classList.add('wrong');
            }
        });
    }

    // Show next button with countdown
    const nextBtn = document.getElementById('next-btn');
    nextBtn.classList.add('visible');

    let secondsLeft = Math.ceil(delay / 1000);
    nextBtn.textContent = `NÄSTA FRÅGA (${secondsLeft})`;

    const countdownInterval = setInterval(() => {
        secondsLeft--;
        if (secondsLeft > 0) {
            nextBtn.textContent = `NÄSTA FRÅGA (${secondsLeft})`;
        } else {
            clearInterval(countdownInterval);
            nextBtn.textContent = 'NÄSTA FRÅGA ►';
        }
    }, 1000);

    // Auto-advance
    setTimeout(() => {
        clearInterval(countdownInterval);
        if (answered) {
            nextQuestion();
        }
    }, delay);
}

// Submit text answer
function submitTextAnswer() {
    const input = document.getElementById('text-input').value;
    if (input.trim()) {
        checkAnswer(input);
    }
}

// Handle enter key for text input
document.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') {
        const nameInputContainer = document.getElementById('name-input-container');
        if (nameInputContainer.classList.contains('visible')) {
            saveHighscore();
            return;
        }
        const textContainer = document.getElementById('text-input-container');
        if (textContainer.style.display !== 'none' && !answered) {
            submitTextAnswer();
        } else if (answered) {
            nextQuestion();
        }
    }
});

// Next question
function nextQuestion() {
    currentQuestion++;
    if (currentQuestion >= 10) {
        endGame();
    } else {
        showQuestion();
    }
}

// End game
function endGame() {
    clearInterval(timerInterval);

    document.getElementById('quiz-screen').classList.remove('active');
    document.getElementById('results-screen').classList.add('active');

    document.getElementById('final-score').textContent = score;

    const minutes = Math.floor(timer / 60).toString().padStart(2, '0');
    const seconds = (timer % 60).toString().padStart(2, '0');
    const gameDifficultyNames = { easy: 'LÄTT', medium: 'NORMAL', hard: 'SVÅR', mixed: 'BLANDAD' };
    const modeNames = { multiple: 'FLERVAL', text: 'FRITEXT', mixed: 'BLANDAD' };

    document.getElementById('stats').innerHTML = `
        RÄTTA SVAR: ${correctAnswers}/10<br>
        TID: ${minutes}:${seconds}<br>
        SVÅRIGHETSGRAD: ${gameDifficultyNames[difficulty]}<br>
        SPELLÄGE: ${modeNames[gameMode]}
    `;

    // Check if highscore
    const highscores = getHighscores();
    const isHighscore = highscores.length < 10 || score > highscores[highscores.length - 1]?.score;

    if (isHighscore && score > 0) {
        document.getElementById('name-input-container').classList.add('visible');
        document.getElementById('name-input').focus();
        playSound('fanfare');
    } else {
        document.getElementById('name-input-container').classList.remove('visible');
    }

    updateResultHighscore();
}

// Get highscores from localStorage
function getHighscores() {
    const stored = localStorage.getItem('birdQuizHighscores');
    return stored ? JSON.parse(stored) : [];
}

// Save highscore
function saveHighscore() {
    const name = document.getElementById('name-input').value.trim() || 'ANONYM';
    const highscores = getHighscores();

    highscores.push({
        name: name.toUpperCase().substring(0, 10),
        score: score,
        correct: correctAnswers,
        time: timer,
        difficulty: difficulty,
        mode: gameMode,
        date: new Date().toISOString()
    });

    highscores.sort((a, b) => b.score - a.score);
    highscores.splice(10); // Keep only top 10

    localStorage.setItem('birdQuizHighscores', JSON.stringify(highscores));

    document.getElementById('name-input-container').classList.remove('visible');
    updateResultHighscore();
    playSound('highscore');
}

// Update highscore lists
function updateHighscoreList(elementId, highlightScore = null) {
    const highscores = getHighscores();
    const list = document.getElementById(elementId);

    if (highscores.length === 0) {
        list.innerHTML = '<li><span>Inga poäng ännu</span></li>';
        return;
    }

    const diffNames = { easy: 'L', medium: 'N', hard: 'S', mixed: 'B' };
    list.innerHTML = highscores.map((hs, index) => {
        const isNew = highlightScore && hs.score === highlightScore;
        const diff = diffNames[hs.difficulty] || '?';
        const correct = hs.correct !== undefined ? hs.correct : '?';
        return `
            <li class="${isNew ? 'new-score' : ''}">
                <span><span class="rank">${index + 1}.</span> ${hs.name}</span>
                <span>${correct}/10 [${diff}] ${hs.score}p</span>
            </li>
        `;
    }).join('');
}

function updateMenuHighscore() {
    updateHighscoreList('menu-highscore');
}

function updateResultHighscore() {
    updateHighscoreList('result-highscore', score);
}

// Toggle sound
function toggleSound() {
    soundEnabled = !soundEnabled;
    localStorage.setItem('birdQuizSound', soundEnabled ? 'on' : 'off');
    updateSoundButton();
}

// Update sound button display
function updateSoundButton() {
    const btn = document.getElementById('sound-btn');
    if (btn) {
        btn.textContent = soundEnabled ? '🔊 LJUD PÅ' : '🔇 LJUD AV';
    }
}

// Play sounds (simple beeps using Web Audio API)
function playSound(type) {
    if (!soundEnabled) return;
    try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioCtx.createOscillator();
        const gainNode = audioCtx.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioCtx.destination);

        if (type === 'correct') {
            oscillator.frequency.setValueAtTime(523.25, audioCtx.currentTime); // C5
            oscillator.frequency.setValueAtTime(659.25, audioCtx.currentTime + 0.1); // E5
            oscillator.frequency.setValueAtTime(783.99, audioCtx.currentTime + 0.2); // G5
        } else if (type === 'wrong') {
            oscillator.frequency.setValueAtTime(200, audioCtx.currentTime);
            oscillator.frequency.setValueAtTime(150, audioCtx.currentTime + 0.1);
        } else if (type === 'highscore') {
            oscillator.frequency.setValueAtTime(523.25, audioCtx.currentTime);
            oscillator.frequency.setValueAtTime(659.25, audioCtx.currentTime + 0.15);
            oscillator.frequency.setValueAtTime(783.99, audioCtx.currentTime + 0.3);
            oscillator.frequency.setValueAtTime(1046.50, audioCtx.currentTime + 0.45);
        } else if (type === 'fanfare') {
            // Triumphant fanfare melody
            const osc2 = audioCtx.createOscillator();
            const gain2 = audioCtx.createGain();
            osc2.connect(gain2);
            gain2.connect(audioCtx.destination);

            // Main melody - trumpet-like fanfare
            oscillator.frequency.setValueAtTime(392.00, audioCtx.currentTime);        // G4
            oscillator.frequency.setValueAtTime(392.00, audioCtx.currentTime + 0.15); // G4
            oscillator.frequency.setValueAtTime(523.25, audioCtx.currentTime + 0.3);  // C5
            oscillator.frequency.setValueAtTime(659.25, audioCtx.currentTime + 0.5);  // E5
            oscillator.frequency.setValueAtTime(783.99, audioCtx.currentTime + 0.7);  // G5
            oscillator.frequency.setValueAtTime(1046.50, audioCtx.currentTime + 0.9); // C6
            oscillator.frequency.setValueAtTime(783.99, audioCtx.currentTime + 1.1);  // G5
            oscillator.frequency.setValueAtTime(1046.50, audioCtx.currentTime + 1.3); // C6 (hold)

            // Harmony
            osc2.frequency.setValueAtTime(261.63, audioCtx.currentTime);        // C4
            osc2.frequency.setValueAtTime(261.63, audioCtx.currentTime + 0.15); // C4
            osc2.frequency.setValueAtTime(329.63, audioCtx.currentTime + 0.3);  // E4
            osc2.frequency.setValueAtTime(392.00, audioCtx.currentTime + 0.5);  // G4
            osc2.frequency.setValueAtTime(523.25, audioCtx.currentTime + 0.7);  // C5
            osc2.frequency.setValueAtTime(659.25, audioCtx.currentTime + 0.9);  // E5
            osc2.frequency.setValueAtTime(523.25, audioCtx.currentTime + 1.1);  // C5
            osc2.frequency.setValueAtTime(659.25, audioCtx.currentTime + 1.3);  // E5

            oscillator.type = 'sawtooth';
            osc2.type = 'triangle';

            gainNode.gain.setValueAtTime(0.15, audioCtx.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 1.8);
            gain2.gain.setValueAtTime(0.1, audioCtx.currentTime);
            gain2.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 1.8);

            oscillator.start(audioCtx.currentTime);
            oscillator.stop(audioCtx.currentTime + 1.8);
            osc2.start(audioCtx.currentTime);
            osc2.stop(audioCtx.currentTime + 1.8);
            return;
        }

        oscillator.type = 'square';
        gainNode.gain.setValueAtTime(0.1, audioCtx.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.5);

        oscillator.start(audioCtx.currentTime);
        oscillator.stop(audioCtx.currentTime + 0.5);
    } catch (e) {
        // Audio not supported
    }
}

// Restart game
function restartGame() {
    document.getElementById('results-screen').classList.remove('active');
    document.getElementById('mode-screen').classList.remove('active');
    document.getElementById('start-screen').classList.add('active');
    updateMenuHighscore();
}

// Zoom image
function toggleZoom() {
    const overlay = document.getElementById('zoom-overlay');
    const zoomImg = document.getElementById('zoom-image');
    const birdImg = document.getElementById('bird-image');

    if (overlay.classList.contains('visible')) {
        overlay.classList.remove('visible');
    } else {
        zoomImg.src = birdImg.src;
        overlay.classList.add('visible');
    }
}

// Initialize
createStars();
loadBirds();
updateSoundButton();

// Service Worker registration
let newWorker;

if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').then(reg => {
        reg.addEventListener('updatefound', () => {
            newWorker = reg.installing;
            newWorker.addEventListener('statechange', () => {
                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                    // New version available
                    document.getElementById('update-banner').classList.add('visible');
                }
            });
        });
    });

    // Reload when new service worker takes over
    navigator.serviceWorker.addEventListener('controllerchange', () => {
        window.location.reload();
    });
}

function updateApp() {
    if (newWorker) {
        newWorker.postMessage('skipWaiting');
    }
}
