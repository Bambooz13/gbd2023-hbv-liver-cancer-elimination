# 34_bapc_holdout.R — S10: BAPC 死亡率投影回代验证
# 拟合 1990-2016, 预测 2017-2023; 实体 = Global + 2023 死亡前 10 国
# 模型/先验/采样与 26_bapc.R 完全一致 (唯一差异: fit_end=2016, 输出 2017-2023)
# 输出: output/tables/bapc_holdout.csv (location, year, asmr_med/lo/hi)
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressMessages(library(INLA))
inla.setOption(num.threads = "2:1")

ROOT <- "C:/Users/86187/gbd2023-hbv-hcc-elimination"
deaths <- read.csv(file.path(ROOT, "output/clean/bapc_input_deaths.csv"),
                   fileEncoding = "UTF-8-BOM", check.names = FALSE)
pop <- read.csv(file.path(ROOT, "output/clean/bapc_input_pop.csv"),
                fileEncoding = "UTF-8-BOM", check.names = FALSE)
wt <- read.csv(file.path(ROOT, "output/clean/gbd_std_weights_10plus.csv"),
               fileEncoding = "UTF-8-BOM", check.names = FALSE)

AGES <- c(paste0(seq(10, 90, 5), "-", seq(14, 94, 5), " years"), "95+ years")
stopifnot(identical(sort(wt$age), sort(AGES)))
w <- wt$weight[match(AGES, wt$age)]
YEARS <- 1990:2023   # 只需历史窗口
A <- length(AGES)
NSAMP <- 500
FIT_END <- 2016L

LOCS <- c("Global", "China", "India", "Nigeria", "Republic of Korea",
          "Viet Nam", "Thailand", "Indonesia",
          "Democratic Republic of the Congo", "Japan",
          "United States of America")
stopifnot(all(LOCS %in% unique(pop$location)))

prior <- list(prec = list(prior = "loggamma", param = c(1, 5e-4)))

res_list <- list()
for (loc in LOCS) {
  t0 <- Sys.time()
  dl <- deaths[deaths$location == loc, ]
  pl <- pop[pop$location == loc, ]
  grid <- expand.grid(age = AGES, year = YEARS, stringsAsFactors = FALSE)
  grid$a <- match(grid$age, AGES)
  grid$t <- grid$year - 1989
  grid$c <- 5 * (A - grid$a) + grid$t
  grid$pop <- pl$pop[match(paste(grid$age, grid$year),
                           paste(pl$age, pl$year))]
  dmatch <- dl$deaths[match(paste(grid$age, grid$year),
                            paste(dl$age, dl$year))]
  grid$y <- ifelse(grid$year <= FIT_END, round(dmatch), NA)
  stopifnot(!any(is.na(grid$pop)),
            !any(is.na(grid$y[grid$year <= FIT_END])))
  grid$eps <- seq_len(nrow(grid))

  fml <- y ~ 1 + f(a, model = "rw2", hyper = prior, constr = TRUE) +
    f(t, model = "rw2", hyper = prior, constr = TRUE) +
    f(c, model = "rw2", hyper = prior, constr = TRUE) +
    f(eps, model = "iid", hyper = list(prec = list(prior = "loggamma",
                                                   param = c(1, 5e-3))))
  fit <- inla(fml, family = "poisson", data = grid, E = grid$pop,
              control.predictor = list(link = 1, compute = TRUE),
              control.compute = list(config = TRUE),
              control.inla = list(strategy = "simplified.laplace",
                                  int.strategy = "eb"))
  samp <- inla.posterior.sample(NSAMP, fit, selection = list(Predictor = 0))
  lam <- sapply(samp, function(s) exp(s$latent[, 1]))

  idx_mat <- matrix(seq_len(nrow(grid)), nrow = A)
  for (yy in 2017:2023) {
    j <- which(YEARS == yy)
    lam_y <- lam[idx_mat[, j], , drop = FALSE]
    asr_s <- colSums(lam_y * w) * 1e5
    res_list[[length(res_list) + 1]] <- data.frame(
      location = loc, year = yy,
      asmr_med = median(asr_s),
      asmr_lo = quantile(asr_s, 0.025), asmr_hi = quantile(asr_s, 0.975))
  }
  cat(sprintf("%s done in %.1fs\n", loc,
              as.numeric(difftime(Sys.time(), t0, units = "secs"))))
}

out <- do.call(rbind, res_list)
write.csv(out, file.path(ROOT, "output/tables/bapc_holdout.csv"),
          row.names = FALSE)
cat("WROTE bapc_holdout.csv", nrow(out), "rows\n")
