if(CONFIG_SHIELD_FAKE_BAY)
  target_sources(app PRIVATE bay.c)
  target_include_directories(app PRIVATE ${CARTRIDGES_DIR})
endif()
