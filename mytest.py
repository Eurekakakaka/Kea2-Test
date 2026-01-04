import unittest
import uiautomator2 as u2

from time import sleep
from kea2 import precondition, prob, KeaTestRunner, Options
from kea2.u2Driver import U2Driver

import random

class Omni_Notes_Sample(unittest.TestCase):

    def setUp(self):
        self.d = u2.connect()
        initialize_environment(self.d) # 在测试启动前，检查并补齐5条笔记

    # --- 新增的引导函数 ---
    @prob(0.5)
    @precondition(lambda self:
                  self.d(text="笔记").exists  # 确保在主页面
                  and not self.d(resourceId="it.feio.android.omninotes.alpha:id/action_mode_close_button").exists
                  # 且未进入多选
                  )
    def test_guideToRandomMultiSelect(self):
        """
        引导动作：随机选中 2 到 5 条笔记，以触发深层性质测试
        """
        # 获取所有笔记的条目识别点
        notes = self.d(resourceId="it.feio.android.omninotes.alpha:id/root")
        total_notes = notes.count
        print(f"笔记总数为{total_notes}")

        if total_notes < 2:
            print("[WARN] 笔记总数不足 2 条，无法执行随机多选引导")
            return

        # 随机决定选中多少条（最小值 2，最大值不超过 5 且不超过当前总数）
        target_count = random.randint(2, min(5, total_notes))
        print(f"[GUIDE] 计划随机选中 {target_count} 条笔记...")

        # 1. 选中第 1 条：必须长按以开启多选模式
        notes[0].long_click(duration=3.0)
        sleep(1)

        # 2. 选中后续条目：使用循环进行普通点击
        for i in range(1, target_count):
            notes[i].click()
            sleep(0.5)
            print(f"[GUIDE] 已选中第 {i + 1} 条")

        # 获取最终顶部标题显示的数字进行确认
        final_count = self.d(resourceId="it.feio.android.omninotes.alpha:id/action_bar_title").get_text()
        print(f"[GUIDE] 引导完成，当前屏幕显示已选中: {final_count}")


    # --- 新增的性质测试案例 ---
    @prob(1)
    @precondition(
        # 前置条件：顶部选中计数器存在，且显示的数字大于等于 2
        lambda self: self.d(resourceId="it.feio.android.omninotes.alpha:id/action_bar_title").exists
                     and self.d(resourceId="it.feio.android.omninotes.alpha:id/action_bar_title").get_text().isdigit()
                     and int(self.d(resourceId="it.feio.android.omninotes.alpha:id/action_bar_title").get_text()) >= 2
    )
    def test_merge_option_property(self):
        """
        性质：多选合并功能的可见性
        描述：当选中笔记数 >= 2 时，点击更多选项后必须存在“合并”按钮。
        """
        count = self.d(resourceId="it.feio.android.omninotes.alpha:id/action_bar_title").get_text()
        print(f"[INFO] 检测到选中数量为 {count}，正在验证合并性质...")

        # 1. 点击右上角“更多选项”
        self.d(description="更多选项").click()
        sleep(1)

        # 2. 断言：“合并”菜单项必须存在
        is_merge_visible = self.d(text="合并").exists

        # 结果判定
        assert is_merge_visible, f"错误：选中 {count} 条笔记时菜单中缺失‘合并’选项！"
        print("[SUCCESS] 性质验证通过：合并选项正确显示。")

        # 验证完后点击返回，关闭菜单以便 Fastbot 继续测试
        if is_merge_visible:
            self.d.press("back")
            exit_button = self.d(resourceId="it.feio.android.omninotes.alpha:id/action_mode_close_button")
            exit_button.click()

URL = "https://github.com/federicoiosue/Omni-Notes/releases/download/6.2.0_alpha/OmniNotes-alphaRelease-6.2.0.apk"
FALL_BACK_URL = "https://gitee.com/XixianLiang/Kea2/raw/main/omninotes.apk"
PACKAGE_NAME = "it.feio.android.omninotes.alpha"
FILE_NAME = "omninotes.apk"


def download_omninotes():
    import socket
    socket.setdefaulttimeout(30)
    try:
        import urllib.request
        urllib.request.urlretrieve(URL, FILE_NAME)
    except Exception as e:
        print(f"[WARN] Download from {URL} failed: {e}. Try to download from fallback URL {FALL_BACK_URL}", flush=True)
        try:
            urllib.request.urlretrieve(FALL_BACK_URL, FILE_NAME)
        except Exception as e2:
            print(f"[ERROR] Download from fallback URL {FALL_BACK_URL} also failed: {e2}", flush=True)
            raise e2


def check_installation(serial=None):
    import os
    from pathlib import Path

    d = u2.connect(serial)
    # automatically install omni-notes
    if PACKAGE_NAME not in d.app_list():
        if not os.path.exists(Path(".") / FILE_NAME):
            print(f"[INFO] omninote.apk not exists. Downloading from {URL}", flush=True)
            download_omninotes()
        print("[INFO] Installing omninotes.", flush=True)
        d.app_install(FILE_NAME)
    d.stop_uiautomator()


def initialize_environment(d):
    """
    在测试启动前，检查并补齐 5 条笔记
    """
    print("[INIT] 正在检查环境数据...")
    # 确保 App 已启动并处于主界面
    d.app_start(PACKAGE_NAME)
    sleep(2)

    notes = d(resourceId="it.feio.android.omninotes.alpha:id/root")
    current_count = notes.count

    if current_count < 2:
        need_to_create = 5 - current_count
        print(f"[INIT] 当前笔记仅有 {current_count} 条，开始自动补齐 {need_to_create} 条...")

        for i in range(need_to_create):
            # 1. 点击右下角加号
            d(resourceId="it.feio.android.omninotes.alpha:id/fab_expand_menu_button").click()
            sleep(1)
            d(resourceId="it.feio.android.omninotes.alpha:id/fab_note").click()

            # 2. 填写标题
            random_title = f"Test Note {random.randint(100, 999)}"
            d(resourceId="it.feio.android.omninotes.alpha:id/detail_title").set_text(random_title)
            sleep(1)
            # 3. 点击左上角返回保存
            d(description="抽屉打开").click()
            sleep(1.5)
            print(f"[INIT] 成功创建: {random_title}")
    else:
        print(f"[INIT] 当前已有 {current_count} 条笔记，环境就绪。")

if __name__ == "__main__":
    check_installation(serial=None)



    KeaTestRunner.setOptions(
        Options(
            driverName="d",
            Driver=U2Driver,
            packageNames=[PACKAGE_NAME],
            # serial="emulator-5554",   # specify the serial
            maxStep=10,
            profile_period=10,
            take_screenshots=True,  # whether to take screenshots, default is False
            # running_mins=10,  # specify the maximal running time in minutes, default value is 10m
            # throttle=200,   # specify the throttle in milliseconds, default value is 200ms
            agent="u2"  # 'native' for running the vanilla Fastbot, 'u2' for running Kea2
        )
    )
    unittest.main(testRunner=KeaTestRunner)