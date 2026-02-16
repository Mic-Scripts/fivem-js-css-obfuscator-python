import os
import shutil
import subprocess
import sys

REQUIRED_PACKAGES = {
    "javascript-obfuscator": "javascript-obfuscator",
    "cleancss": "clean-css-cli"
}

EXCLUDED_JS_FILES = ["locales.js"]


def check_command_exists(command):
    try:
        subprocess.run(
            command, shell=True, capture_output=True, text=True
        )
        return True
    except FileNotFoundError:
        return False


def check_and_install_dependencies():
    missing = []

    for cmd, pkg in REQUIRED_PACKAGES.items():
        result = subprocess.run(
            f"{cmd} --version", shell=True, capture_output=True, text=True
        )
        if result.returncode != 0:
            missing.append((cmd, pkg))

    if not missing:
        return True

    print("\n⚠️  The following npm packages are required but not installed:\n")
    for cmd, pkg in missing:
        print(f"   - {pkg}")

    answer = input("\nWould you like to install them now? (y/n): ").strip().lower()
    if answer not in ("y", "yes"):
        print("❌ Cannot continue without the required packages.")
        return False

    for cmd, pkg in missing:
        print(f"📦 Installing {pkg}...")
        result = subprocess.run(
            f"npm install -g {pkg}", shell=True, capture_output=True, text=True
        )
        if result.returncode != 0:
            print(f"❌ Failed to install {pkg}. Error:\n{result.stderr}")
            return False
        print(f"✅ {pkg} installed successfully.")

    return True


def obfuscate_js(file_path):
    cmd = (
        f'javascript-obfuscator "{file_path}" --output "{file_path}" '
        f"--compact true --control-flow-flattening true "
        f"--string-array true --string-array-encoding base64"
    )
    subprocess.run(cmd, shell=True, capture_output=True)

    if os.path.isdir(file_path):
        inner_files = os.listdir(file_path)
        if inner_files:
            real_file = os.path.join(file_path, inner_files[0])
            temp_fix = file_path + "_fix"
            shutil.move(real_file, temp_fix)
            shutil.rmtree(file_path)
            os.rename(temp_fix, file_path)


def minify_css(file_path):
    temp_css = file_path + ".tmp"
    cmd = f'cleancss -o "{temp_css}" "{file_path}"'
    subprocess.run(cmd, shell=True, capture_output=True)
    if os.path.exists(temp_css):
        os.replace(temp_css, file_path)


def protect_script():
    print("\n🔐 FiveM JS & CSS Obfuscator\n")

    if not check_and_install_dependencies():
        sys.exit(1)

    folder_name = input("📁 Resource folder name: ").strip()

    if not os.path.exists(folder_name):
        print(f"❌ Folder not found: {folder_name}")
        return

    build_dir = "temp_build_folder"
    dist_folder = os.path.join(build_dir, folder_name)

    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)

    shutil.copytree(folder_name, dist_folder)
    print("✅ Build environment ready...\n")

    js_count = 0
    css_count = 0

    for root, dirs, files in os.walk(dist_folder):
        for file in files:
            file_path = os.path.join(root, file)

            if file.endswith(".js"):
                if file.lower() in EXCLUDED_JS_FILES:
                    print(f"⏩ Skipping: {file} (excluded)")
                    continue
                print(f"🔒 Obfuscating: {file}")
                obfuscate_js(file_path)
                js_count += 1

            elif file.endswith(".css"):
                print(f"🎨 Minifying: {file}")
                minify_css(file_path)
                css_count += 1

    print(f"\n📦 Compressing into {folder_name}.zip...")
    shutil.make_archive(folder_name, "zip", root_dir=build_dir, base_dir=folder_name)

    shutil.rmtree(build_dir)

    print("\n" + "—" * 40)
    print("🚀 DONE!")
    print(f"   Files processed: {js_count} JS, {css_count} CSS")
    print(f"   Output: {folder_name}.zip")
    print(f"   Internal structure: {folder_name}/...")
    print("—" * 40 + "\n")


if __name__ == "__main__":
    protect_script()
