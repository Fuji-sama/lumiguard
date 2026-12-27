#ifndef LUMIGUARD_MODEL_RF_H
#define LUMIGUARD_MODEL_RF_H

#define RF_N_FEATURES 6
#define RF_N_CLASSES 3
#define RF_N_TREES 8

static const float RF_MEAN[RF_N_FEATURES] = {0.748575f, 2.805574f, 3.880127f, 3.112698f, 0.072729f, 0.109274f};
static const float RF_STD[RF_N_FEATURES] = {0.638094f, 2.367973f, 1.434185f, 3.178299f, 0.067393f, 0.159611f};

static inline int rf_tree_0(const float x[RF_N_FEATURES]) {
  if (x[0] <= 0.123636f) {
    if (x[0] <= -0.751388f) {
      if (x[2] <= -0.352796f) {
        return 0;
      } else {
        if (x[2] <= 0.104459f) {
          return 0;
        } else {
          if (x[4] <= -0.396326f) {
            return 0;
          } else {
            return 1;
          }
        }
      }
    } else {
      if (x[4] <= -0.617863f) {
        if (x[5] <= -0.590646f) {
          return 0;
        } else {
          if (x[4] <= -0.750073f) {
            return 0;
          } else {
            return 1;
          }
        }
      } else {
        if (x[2] <= 1.498853f) {
          if (x[2] <= 1.268938f) {
            return 1;
          } else {
            if (x[1] <= 0.526826f) {
              return 1;
            } else {
              return 2;
            }
          }
        } else {
          if (x[5] <= -0.340037f) {
            return 1;
          } else {
            return 2;
          }
        }
      }
    }
  } else {
    return 2;
  }
}

static inline int rf_tree_1(const float x[RF_N_FEATURES]) {
  if (x[0] <= -0.737375f) {
    if (x[2] <= -0.251685f) {
      return 0;
    } else {
      if (x[0] <= -0.754669f) {
        return 0;
      } else {
        if (x[4] <= -0.533729f) {
          return 0;
        } else {
          return 1;
        }
      }
    }
  } else {
    if (x[0] <= -0.145958f) {
      if (x[0] <= -0.679907f) {
        if (x[2] <= 1.083645f) {
          if (x[1] <= -0.560840f) {
            if (x[2] <= 0.656416f) {
              return 1;
            } else {
              return 0;
            }
          } else {
            return 1;
          }
        } else {
          return 0;
        }
      } else {
        if (x[0] <= -0.629620f) {
          if (x[3] <= -0.507409f) {
            if (x[1] <= -0.474692f) {
              return 1;
            } else {
              return 1;
            }
          } else {
            return 1;
          }
        } else {
          return 1;
        }
      }
    } else {
      if (x[0] <= 0.163072f) {
        if (x[1] <= 0.763309f) {
          return 1;
        } else {
          return 2;
        }
      } else {
        return 2;
      }
    }
  }
}

static inline int rf_tree_2(const float x[RF_N_FEATURES]) {
  if (x[4] <= -0.826957f) {
    return 0;
  } else {
    if (x[3] <= 0.436492f) {
      if (x[0] <= 0.110603f) {
        if (x[0] <= -0.719682f) {
          if (x[1] <= -0.729024f) {
            return 0;
          } else {
            if (x[0] <= -0.772065f) {
              return 0;
            } else {
              return 1;
            }
          }
        } else {
          if (x[5] <= -0.340037f) {
            return 1;
          } else {
            if (x[3] <= 0.121858f) {
              return 1;
            } else {
              return 1;
            }
          }
        }
      } else {
        return 2;
      }
    } else {
      if (x[3] <= 0.751126f) {
        if (x[2] <= 0.687151f) {
          if (x[5] <= 0.098528f) {
            return 1;
          } else {
            return 2;
          }
        } else {
          if (x[2] <= 0.931690f) {
            if (x[0] <= 0.167546f) {
              return 1;
            } else {
              return 2;
            }
          } else {
            if (x[2] <= 1.347910f) {
              return 2;
            } else {
              return 2;
            }
          }
        }
      } else {
        if (x[1] <= 0.099847f) {
          if (x[5] <= 0.599746f) {
            return 1;
          } else {
            return 2;
          }
        } else {
          return 2;
        }
      }
    }
  }
}

static inline int rf_tree_3(const float x[RF_N_FEATURES]) {
  if (x[4] <= -0.848896f) {
    return 0;
  } else {
    if (x[1] <= 0.122660f) {
      if (x[0] <= -0.116065f) {
        if (x[1] <= -0.631684f) {
          if (x[5] <= -0.590646f) {
            if (x[0] <= -0.718460f) {
              return 0;
            } else {
              return 1;
            }
          } else {
            return 1;
          }
        } else {
          if (x[4] <= -0.594522f) {
            if (x[4] <= -0.737015f) {
              return 0;
            } else {
              return 1;
            }
          } else {
            return 1;
          }
        }
      } else {
        if (x[5] <= 0.474441f) {
          return 1;
        } else {
          return 2;
        }
      }
    } else {
      if (x[3] <= -0.192776f) {
        if (x[0] <= 0.105103f) {
          return 1;
        } else {
          return 2;
        }
      } else {
        if (x[2] <= 0.534308f) {
          return 2;
        } else {
          if (x[1] <= 0.389250f) {
            return 1;
          } else {
            if (x[1] <= 0.902209f) {
              return 2;
            } else {
              return 2;
            }
          }
        }
      }
    }
  }
}

static inline int rf_tree_4(const float x[RF_N_FEATURES]) {
  if (x[3] <= -0.822043f) {
    if (x[4] <= -0.852643f) {
      return 0;
    } else {
      if (x[0] <= -0.772762f) {
        return 0;
      } else {
        if (x[4] <= -0.306331f) {
          return 0;
        } else {
          return 1;
        }
      }
    }
  } else {
    if (x[0] <= 0.059044f) {
      if (x[5] <= -0.590646f) {
        if (x[0] <= -0.711752f) {
          if (x[0] <= -0.724242f) {
            if (x[4] <= -0.721286f) {
              return 0;
            } else {
              return 0;
            }
          } else {
            if (x[0] <= -0.711979f) {
              return 0;
            } else {
              return 0;
            }
          }
        } else {
          if (x[4] <= -0.802823f) {
            return 0;
          } else {
            return 1;
          }
        }
      } else {
        if (x[0] <= -0.627235f) {
          if (x[0] <= -0.650319f) {
            if (x[2] <= 0.936655f) {
              return 1;
            } else {
              return 0;
            }
          } else {
            return 1;
          }
        } else {
          return 1;
        }
      }
    } else {
      return 2;
    }
  }
}

static inline int rf_tree_5(const float x[RF_N_FEATURES]) {
  if (x[3] <= -0.822043f) {
    if (x[2] <= -0.265221f) {
      return 0;
    } else {
      if (x[2] <= -0.193523f) {
        if (x[2] <= -0.242254f) {
          return 0;
        } else {
          if (x[1] <= -0.729250f) {
            return 1;
          } else {
            return 1;
          }
        }
      } else {
        if (x[1] <= -0.725823f) {
          return 0;
        } else {
          if (x[1] <= -0.700905f) {
            return 1;
          } else {
            return 1;
          }
        }
      }
    }
  } else {
    if (x[5] <= -0.183407f) {
      if (x[4] <= -0.821594f) {
        return 0;
      } else {
        if (x[1] <= 1.039524f) {
          if (x[5] <= -0.590646f) {
            if (x[2] <= 0.366740f) {
              return 1;
            } else {
              return 1;
            }
          } else {
            if (x[0] <= -0.167451f) {
              return 1;
            } else {
              return 1;
            }
          }
        } else {
          return 2;
        }
      }
    } else {
      if (x[3] <= 0.751126f) {
        if (x[5] <= -0.089429f) {
          if (x[2] <= 1.265026f) {
            if (x[0] <= 0.090802f) {
              return 1;
            } else {
              return 2;
            }
          } else {
            return 2;
          }
        } else {
          if (x[2] <= 0.687056f) {
            if (x[1] <= 0.016842f) {
              return 1;
            } else {
              return 2;
            }
          } else {
            return 2;
          }
        }
      } else {
        if (x[1] <= -0.001408f) {
          if (x[4] <= 0.387957f) {
            return 1;
          } else {
            return 2;
          }
        } else {
          return 2;
        }
      }
    }
  }
}

static inline int rf_tree_6(const float x[RF_N_FEATURES]) {
  if (x[0] <= -0.672645f) {
    if (x[3] <= -0.822043f) {
      if (x[2] <= -0.256499f) {
        return 0;
      } else {
        if (x[2] <= 0.107355f) {
          if (x[2] <= -0.241658f) {
            if (x[0] <= -0.796403f) {
              return 0;
            } else {
              return 0;
            }
          } else {
            return 0;
          }
        } else {
          if (x[2] <= 0.170834f) {
            return 1;
          } else {
            return 0;
          }
        }
      }
    } else {
      if (x[4] <= -0.776214f) {
        return 0;
      } else {
        return 1;
      }
    }
  } else {
    if (x[5] <= -0.246059f) {
      if (x[1] <= 0.275572f) {
        if (x[0] <= -0.626874f) {
          if (x[4] <= -0.736941f) {
            return 0;
          } else {
            return 1;
          }
        } else {
          return 1;
        }
      } else {
        if (x[0] <= 0.065876f) {
          if (x[4] <= 0.197432f) {
            if (x[1] <= 0.554967f) {
              return 1;
            } else {
              return 1;
            }
          } else {
            return 1;
          }
        } else {
          return 2;
        }
      }
    } else {
      if (x[5] <= -0.183407f) {
        if (x[1] <= 0.823635f) {
          if (x[2] <= 0.752614f) {
            return 1;
          } else {
            return 1;
          }
        } else {
          return 2;
        }
      } else {
        if (x[5] <= -0.058102f) {
          if (x[1] <= 0.428225f) {
            return 1;
          } else {
            return 2;
          }
        } else {
          return 2;
        }
      }
    }
  }
}

static inline int rf_tree_7(const float x[RF_N_FEATURES]) {
  if (x[0] <= 0.146652f) {
    if (x[4] <= -0.826478f) {
      return 0;
    } else {
      if (x[0] <= -0.698936f) {
        if (x[4] <= -0.650581f) {
          if (x[4] <= -0.773888f) {
            return 0;
          } else {
            if (x[0] <= -0.731765f) {
              return 0;
            } else {
              return 1;
            }
          }
        } else {
          return 1;
        }
      } else {
        if (x[1] <= 0.172594f) {
          return 1;
        } else {
          if (x[1] <= 0.685648f) {
            return 1;
          } else {
            return 2;
          }
        }
      }
    }
  } else {
    return 2;
  }
}

static inline int rf_predict_raw(const float raw[RF_N_FEATURES]) {
  float x[RF_N_FEATURES];
  for (int i = 0; i < RF_N_FEATURES; i++) {
    x[i] = (raw[i] - RF_MEAN[i]) / RF_STD[i];
  }
  int votes[RF_N_CLASSES] = {0, 0, 0};
  votes[rf_tree_0(x)]++;
  votes[rf_tree_1(x)]++;
  votes[rf_tree_2(x)]++;
  votes[rf_tree_3(x)]++;
  votes[rf_tree_4(x)]++;
  votes[rf_tree_5(x)]++;
  votes[rf_tree_6(x)]++;
  votes[rf_tree_7(x)]++;
  int best = 0;
  for (int c = 1; c < RF_N_CLASSES; c++) {
    if (votes[c] > votes[best]) best = c;
  }
  return best;
}

#endif
