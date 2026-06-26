const { ipcRenderer } = require('electron');

const pet = document.getElementById('pet');
const contextMenu = document.getElementById('context-menu');
let currentState = 'idle';
let isDragging = false;
let autoWalkInterval = null;

// 防止右键菜单的默认行为
document.addEventListener('contextmenu', (e) => {
  e.preventDefault();
  showContextMenu(e.clientX, e.clientY);
});

// 点击其他地方隐藏菜单
document.addEventListener('click', () => {
  hideContextMenu();
});

// 显示右键菜单
function showContextMenu(x, y) {
  contextMenu.style.left = x + 'px';
  contextMenu.style.top = y + 'px';
  contextMenu.classList.remove('hidden');
}

// 隐藏右键菜单
function hideContextMenu() {
  contextMenu.classList.add('hidden');
}

// 菜单项点击事件
document.querySelectorAll('.menu-item').forEach(item => {
  item.addEventListener('click', (e) => {
    e.stopPropagation();
    const action = item.dataset.action;
    handleAction(action);
    hideContextMenu();
  });
});

// 处理菜单动作
function handleAction(action) {
  // 清除之前的状态
  pet.className = '';
  clearInterval(autoWalkInterval);

  switch (action) {
    case 'walk':
      startWalking();
      break;
    case 'sleep':
      pet.classList.add('sleeping');
      currentState = 'sleeping';
      break;
    case 'play':
      pet.classList.add('playing');
      currentState = 'playing';
      // 5秒后回到idle状态
      setTimeout(() => {
        pet.className = 'idle';
        currentState = 'idle';
      }, 5000);
      break;
    case 'close':
      ipcRenderer.send('close-app');
      break;
    default:
      pet.classList.add('idle');
      currentState = 'idle';
  }
}

// 开始走动
function startWalking() {
  pet.classList.add('walking');
  currentState = 'walking';

  const { screen } = require('electron');
  const displays = screen.getAllDisplays();
  const primaryDisplay = displays[0];
  const screenWidth = primaryDisplay.workArea.width;

  let direction = 1; // 1 = 右, -1 = 左
  let currentX = window.screenX;
  const speed = 2;

  autoWalkInterval = setInterval(() => {
    currentX += speed * direction;

    // 到达边界时转向
    if (currentX >= screenWidth - 200 || currentX <= 0) {
      direction *= -1;
      pet.style.transform = direction === 1 ? 'scaleX(1)' : 'scaleX(-1)';
    }

    window.moveTo(currentX, window.screenY);
  }, 50);

  // 10秒后停止走动
  setTimeout(() => {
    clearInterval(autoWalkInterval);
    pet.className = 'idle';
    pet.style.transform = 'scaleX(1)';
    currentState = 'idle';
  }, 10000);
}

// 双击宠物触发互动
pet.addEventListener('dblclick', () => {
  if (currentState === 'idle') {
    handleAction('play');
  }
});

// 鼠标进入时的效果
pet.addEventListener('mouseenter', () => {
  if (currentState === 'idle') {
    pet.style.transform = 'scale(1.1)';
  }
});

pet.addEventListener('mouseleave', () => {
  if (currentState === 'idle') {
    pet.style.transform = 'scale(1)';
  }
});

// 随机触发动作
function randomAction() {
  if (currentState === 'idle') {
    const actions = ['play', 'walk'];
    const randomAction = actions[Math.floor(Math.random() * actions.length)];

    // 20%的概率触发随机动作
    if (Math.random() < 0.2) {
      handleAction(randomAction);
    }
  }
}

// 每30秒检查一次是否触发随机动作
setInterval(randomAction, 30000);

console.log('桌面宠物已启动！右键点击查看菜单');
