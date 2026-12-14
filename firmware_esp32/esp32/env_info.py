Import("env")  

platform = env.PioPlatform()
info = {
    "PIO_PLATFORM_VER": "espressif32 %s" % platform.version,
    "PIO_FRAMEWORK_VER": "framework-arduinoespressif32 %s"
    % platform.get_package_version("framework-arduinoespressif32"),
    "PIO_TOOLCHAIN_VER": "toolchain-xtensa-esp-elf %s"
    % platform.get_package_version("toolchain-xtensa-esp-elf"),
    "PIO_BUILD_FLAGS": " ".join(str(f) for f in env.GetProjectOption("build_flags", [])), 
}
for k, v in info.items():
    print("ENV,%s,%s" % (k.lower().replace("pio_", "esp32_"), v))
    env.Append(CPPDEFINES=[(k, env.StringifyMacro(v))])  # noqa: F821
