# 26_bapc.R — 贝叶斯 APC 预测 (INLA, rw2), 1990-2023 → 2024-2030
# 模型: y_at ~ Poisson(n_at·λ_at); log λ = μ + α_a(rw2) + β_t(rw2) + γ_c(rw2) + ε(iid)
#   5 岁年龄组 × 1 年期: cohort 索引 = 5·(A−a) + t (gridfactor=5, Riebler/Held BAPC 同法)
#   精度先验: loggamma(1, 5e-4) (BAPC 包惯例量级); 预测年死亡设 NA 由模型外推
# ASMR: 后验采样 500 次, ASR_t = Σ_a w_a·λ_at·1e5 (w 为 25 号脚本反解的 GBD 标准权重)
# 用法: Rscript 26_bapc.R <start_idx> <end_idx> <outfile> [fit_end_year=2023]
#   fit_end_year=2019 时为预 COVID 敏感性分析 (2020-2023 同样置 NA 外推)
.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
suppressMessages(library(INLA))
inla.setOption(num.threads = "2:1")

args <- commandArgs(trailingOnly = TRUE)
i_start <- as.integer(args[1]); i_end <- as.integer(args[2])
outfile <- args[3]
fit_end <- ifelse(length(args) >= 4, as.integer(args[4]), 2023L)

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
YEARS <- 1990:2030; NOBS <- 1990:2023
A <- length(AGES); TT <- length(YEARS)
NSAMP <- 500

locs <- sort(unique(pop$location))
cat("total locations:", length(locs), "; running", i_start, "to", i_end, "\n")
locs <- locs[i_start:min(i_end, length(locs))]

prior <- list(prec = list(prior = "loggamma", param = c(1, 5e-4)))

res_list <- list()
for (loc in locs) {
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
  grid$y <- ifelse(grid$year <= fit_end, round(dmatch), NA)
  stopifnot(!any(is.na(grid$pop)),
            !any(is.na(grid$y[grid$year <= fit_end])))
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
  lam <- sapply(samp, function(s) exp(s$latent[, 1]))  # (A*T) x NSAMP

  idx_mat <- matrix(seq_len(nrow(grid)), nrow = A)  # 列=年
  for (yy in c(2015, 2023, 2024:2030)) {
    j <- which(YEARS == yy)
    lam_y <- lam[idx_mat[, j], , drop = FALSE]      # A x NSAMP
    asr_s <- colSums(lam_y * w) * 1e5
    cnt_s <- colSums(lam_y * grid$pop[idx_mat[, j]])
    res_list[[length(res_list) + 1]] <- data.frame(
      location = loc, year = yy,
      asmr_med = median(asr_s),
      asmr_lo = quantile(asr_s, 0.025), asmr_hi = quantile(asr_s, 0.975),
      deaths_med = median(cnt_s),
      deaths_lo = quantile(cnt_s, 0.025), deaths_hi = quantile(cnt_s, 0.975))
  }
  cat(sprintf("%s done in %.1fs\n", loc,
              as.numeric(difftime(Sys.time(), t0, units = "secs"))))
}

out <- do.call(rbind, res_list)
write.csv(out, outfile, row.names = FALSE)
cat("WROTE", outfile, nrow(out), "rows\n")
