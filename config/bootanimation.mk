# Accept both display widths and the legacy 16:9 height selectors.
ifneq ($(filter 720 1280,$(TARGET_BOOT_ANIMATION_RES)),)
    PRODUCT_COPY_FILES += vendor/ethereal/bootanimation/1280.zip:system/media/bootanimation.zip
else ifneq ($(filter 1440 2560,$(TARGET_BOOT_ANIMATION_RES)),)
    PRODUCT_COPY_FILES += vendor/ethereal/bootanimation/2560.zip:system/media/bootanimation.zip
else
    # 1080, 1920, 2160 and unspecified targets use the 1080p animation.
    PRODUCT_COPY_FILES += vendor/ethereal/bootanimation/1920.zip:system/media/bootanimation.zip
endif
